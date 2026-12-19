//! Static checkpoints for human and agent review. This module has no executor.
//! Never echo arguments, parser errors, key names or model-authored text.
use super::gate_command;
use praxis_gate::{Action, Platform, Rules};
use praxis_lines::{Parsed, draw, parse_line};
use serde::Deserialize;
use serde_json::{Value, json};

pub const MAX_BYTES: usize = 65536;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Plan {
    platform: String,
    mode: String,
    width: i64,
    height: i64,
    lines: Vec<String>,
}

fn guide(verb: &str) -> bool {
    matches!(
        verb,
        "say" | "done" | "note" | "task" | "wait" | "inspect" | "point_at" | "el_point"
    ) || draw::is_any_draw_verb(verb)
}

fn confirmation(reason: &str) -> &'static str {
    if reason.starts_with("sends:") || reason.starts_with("multiline text") {
        "Confirm the recipient and final message before a possible send."
    } else if reason.starts_with("deletes:") {
        "Verify the selected items and ask before removing them."
    } else if reason.starts_with(praxis_gate::rules::CLOSE_REASON) {
        "Check for unsaved work and ask before closing or quitting."
    } else {
        "Show the effect and ask the user before proceeding."
    }
}

pub fn review(input: &str) -> Result<Value, &'static str> {
    if input.len() > MAX_BYTES {
        return Err("Plan exceeds 64 KiB");
    }
    let plan: Plan =
        serde_json::from_str(input).map_err(|_| "Expected an object with platform, mode, width, height and lines")?;
    let platform = Platform::parse(&plan.platform).ok_or("Choose macos, windows or linux")?;
    if !matches!(plan.mode.as_str(), "guide" | "dry-run") {
        return Err("Only guide and dry-run previews are supported");
    }
    if !(1..=65536).contains(&plan.width) || !(1..=65536).contains(&plan.height) {
        return Err("Specify frame dimensions between 1 and 65536 pixels");
    }
    if !(1..=64).contains(&plan.lines.len()) {
        return Err("Supply 1 to 64 commands");
    }
    let mut rules = Rules::new(platform);
    let mut steps = Vec::new();
    let mut first = None;
    let mut blocked = false;
    let mut budget = draw::DrawBudget::default();
    for (i, line) in plan.lines.iter().enumerate() {
        if line.len() > 8192 || line.contains(['\n', '\r']) {
            return Err("Use one command per line, up to 8192 bytes");
        }
        let parsed = parse_line(
            line,
            Some(plan.width),
            Some(plan.height),
            i as i64,
            None,
            platform == Platform::Windows,
        );
        let (verb, checkpoint, reason) = match parsed {
            None | Some(Parsed::Rejected(_)) => (
                "invalid".to_owned(),
                "revise",
                "Use a valid command and in-frame pixels. Element IDs require a live table.",
            ),
            Some(Parsed::Command(c)) => {
                let cmd = gate_command(&c.verb, &c.args);
                let verdict = rules.rule_check(&cmd, &[]);
                let (checkpoint, reason) = if verdict.as_ref().is_some_and(|v| v.action == Action::Deny) {
                    ("revise", "The local safety rules refuse this command.")
                } else if plan.mode == "guide" && !guide(&c.verb) {
                    ("revise", "Guide leaves actions to the user. Point or explain instead.")
                } else if draw::is_any_draw_verb(&c.verb) && budget.check(&c.verb, &c.args, 0.0).is_some() {
                    ("revise", "Reduce overlays or split the explanation into turns.")
                } else if let Some(verdict) = verdict {
                    ("ask", confirmation(&verdict.reason))
                } else if rules.needs_risk_check(&cmd, &[]) || !guide(&c.verb) {
                    (
                        "observe",
                        "Check the active target, permissions and expected result against a fresh observation.",
                    )
                } else {
                    ("preview", "Review the explanation or observation with the user.")
                };
                if checkpoint != "revise" {
                    rules.note_ran(&cmd);
                }
                (c.verb, checkpoint, reason)
            }
        };
        if checkpoint == "revise" {
            blocked = true;
        }
        if checkpoint != "preview" && first.is_none() {
            first = Some(i + 1);
        }
        steps.push(json!({"step":i+1,"verb":verb,"checkpoint":checkpoint,"reason":reason}));
    }
    let release = !rules.held.is_empty();
    let next = if blocked {
        "revise"
    } else if release {
        "release"
    } else if first.is_some() {
        "inspect"
    } else {
        "review"
    };
    Ok(
        json!({"preview_only":true,"authorized":false,"mode":plan.mode,"platform":plan.platform,
        "steps":steps,"first_checkpoint":first,"release_required":release,"next":next}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    fn plan(mode: &str, lines: &[&str]) -> Value {
        review(&json!({"mode":mode,"platform":"macos","width":800,"height":600,"lines":lines}).to_string()).unwrap()
    }
    #[test]
    fn chord_and_cleanup() {
        let p = plan("dry-run", &["hold cmd", "press w"]);
        assert_eq!(p["steps"][1]["checkpoint"], "ask");
        assert_eq!(p["next"], "release");
        assert_eq!(plan("dry-run", &["hold cmd", "release all"])["release_required"], false);
    }
    #[test]
    fn no_payload_or_authorization() {
        let p = plan(
            "guide",
            &["say \"personal detail\"", "type \"private\"", "click 800 0", "bogus"],
        );
        assert_eq!(p["steps"][0]["checkpoint"], "preview");
        assert_eq!(p["steps"][1]["checkpoint"], "revise");
        assert_eq!(p["steps"][2]["verb"], "invalid");
        assert_eq!(p["next"], "revise");
        assert_eq!(p["authorized"], false);
        for text in ["personal", "private", "bogus"] {
            assert!(!p.to_string().contains(text));
        }
    }
    #[test]
    fn rejects_unbounded_or_acting_requests() {
        for (mode, lines) in [
            ("drive", vec!["click 1 2"]),
            ("guide", vec!["say hi\nclick 1 1"]),
            ("guide", vec!["wait 1"; 65]),
        ] {
            assert!(
                review(&json!({"mode":mode,"platform":"linux","width":80,"height":60,"lines":lines}).to_string())
                    .is_err()
            );
        }
    }
}
