//! A notebook is an untrusted sequence of learner statements. Replay derives
//! observations and suggestions. No confidence scores or credentials are imported.
mod course;
#[cfg(target_arch = "wasm32")]
mod wasm;

use course::{Concept, ORDER};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};

const SCHEMA: &str = "lfnu.praxis.solar.v1";
const LIMIT: usize = 128;
pub const INPUT_LIMIT: usize = 512 * 1024;
type Result<T> = std::result::Result<T, &'static str>;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    #[serde(default)]
    book: Book,
    #[serde(default, deserialize_with = "present")]
    action: Option<Event>,
}

// Reject an explicit null where the contract permits omission.
fn present<'de, D: serde::Deserializer<'de>>(d: D) -> std::result::Result<Option<Event>, D::Error> {
    Event::deserialize(d).map(Some)
}

#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct Book {
    schema: String,
    revision: usize,
    events: Vec<Event>,
}
impl Default for Book {
    fn default() -> Self {
        Self {
            schema: SCHEMA.into(),
            revision: 0,
            events: vec![],
        }
    }
}

#[derive(Serialize, Deserialize, PartialEq, Copy, Clone)]
#[serde(rename_all = "lowercase")]
enum Support {
    Solo,
    Assisted,
    Ai,
}

#[derive(Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
enum Role {
    Hint,
    Question,
    Research,
}

#[derive(Serialize, Deserialize)]
#[serde(tag = "kind", rename_all = "lowercase", deny_unknown_fields)]
enum Event {
    Goal {
        at: usize,
        concept: Concept,
    },
    Hint {
        at: usize,
        concept: Concept,
        case: usize,
    },
    Consult {
        at: usize,
        concept: Concept,
        case: usize,
        role: Role,
    },
    Attempt {
        at: usize,
        concept: Concept,
        case: usize,
        estimate: u32,
        support: Support,
        note: String,
    },
    Challenge {
        at: usize,
        concept: Concept,
        target: usize,
        note: String,
    },
    Reflect {
        at: usize,
        concept: Concept,
        target: usize,
        note: String,
    },
}

struct Check {
    id: usize,
    concept: Concept,
    matched: bool,
    supported: bool,
    disputed: bool,
    reflected: bool,
    record: Value,
}

#[derive(Default)]
struct Track {
    attempted: usize,
    hint: bool,
}

fn check_note(note: &str) -> Result<()> {
    if note.trim().is_empty() || note.chars().count() > 600 || note.chars().any(|c| c.is_control() && c != '\n') {
        return Err("Use 1–600 characters of plain text.");
    }
    Ok(())
}

fn replay(book: &Book) -> Result<Value> {
    if book.schema != SCHEMA || book.events.len() != book.revision || book.revision > LIMIT {
        return Err("Check the notebook version, revision and event count.");
    }
    let mut goal = Concept::Design;
    let mut checks: Vec<Check> = vec![];
    let mut tracks = ORDER.map(|_| Track::default());
    for (index, event) in book.events.iter().enumerate() {
        use Event::*;
        let (at, concept) = match *event {
            Goal { at, concept }
            | Hint { at, concept, .. }
            | Consult { at, concept, .. }
            | Attempt { at, concept, .. }
            | Challenge { at, concept, .. }
            | Reflect { at, concept, .. } => (at, concept),
        };
        if at != index {
            return Err("Revision conflict. Reload the latest notebook.");
        }
        let track = &mut tracks[concept as usize];
        let id = index + 1;
        match event {
            Goal { .. } => goal = concept,
            Hint { case, .. } => {
                if *case != track.attempted + 1 || track.hint {
                    return Err("Hint does not match the open case.");
                }
                track.hint = true;
            }
            Consult { case, .. } => {
                if !track.hint || *case != track.attempted + 1 {
                    return Err("Request a course hint for this case first.");
                }
            }
            Attempt {
                case,
                estimate,
                support,
                note,
                ..
            } => {
                if *case != track.attempted + 1 || *estimate > 100_000 {
                    return Err("Check the case number and estimate.");
                }
                check_note(note)?;
                let (trial, answer, experiment) = concept.trial(*case);
                let matched = *estimate == answer;
                let supported = track.hint || *support != Support::Solo;
                let probe = concept.probe(&trial, *estimate, answer);
                let record = json!({"probe":probe,"id":id,"concept":concept,"trial":trial,"expected":answer,"experiment":experiment,"matched":matched,
                    "hint":track.hint,"supported":supported,"source":concept.card()["source"]});
                checks.push(Check {
                    id,
                    concept,
                    matched,
                    supported,
                    disputed: false,
                    reflected: false,
                    record,
                });
                track.hint = false;
                track.attempted += 1;
            }
            Challenge { target, note, .. } | Reflect { target, note, .. } => {
                check_note(note)?;
                let check = checks
                    .iter_mut()
                    .find(|c| c.id == *target && c.concept == concept && !c.disputed)
                    .ok_or("Choose an earlier, active attempt for the same concept.")?;
                if matches!(event, Challenge { .. }) {
                    check.disputed = true;
                } else {
                    check.reflected = true;
                }
            }
        }
    }
    let mut cards = Vec::new();
    let mut ready = [false; 5];
    for concept in ORDER {
        let track = &tracks[concept as usize];
        let recent: Vec<_> = checks
            .iter()
            .rev()
            .filter(|c| c.concept == concept && !c.disputed)
            .take(2)
            .collect();
        let (state, role, why, step) = match recent.as_slice() {
            [] => (
                "discover",
                "Socratic mentor",
                "No active attempt yet. Make a prediction and explain your reasoning.",
                "predict",
            ),
            [a, b] if !a.supported && !b.supported && a.matched != b.matched => (
                "compare",
                "Learning coordinator",
                "Two unaided reports disagree. Compare the settings with a teacher and try a fresh case.",
                "check",
            ),
            [a, ..] if !a.matched => (
                "explore",
                "Tutor",
                "The estimate differs from the simulation. Check the units and test one change.",
                "hint",
            ),
            [a, ..] if a.supported => (
                "retry",
                "Socratic mentor",
                "You matched with support. Try another setting without a hint.",
                "transfer",
            ),
            [a, b] if b.matched && !b.supported && a.record["trial"]["factors"] != b.record["trial"]["factors"] => {
                ready[concept as usize] = true;
                (
                    "extend",
                    "Creation mentor",
                    "Two matches with no reported help. Build a design brief for human review.",
                    "create",
                )
            }
            _ => (
                "transfer",
                "Assessment mentor",
                "A match with no reported help. Test the idea with different inputs.",
                "transfer",
            ),
        };
        let mut card = concept.card();
        let next = track.attempted + 1;
        card["trial"] = concept.trial(next).0;
        card["hintUsed"] = json!(track.hint);
        card["inference"] = json!({"state":state,"role":role,"reason":why,"step":step,
            "basis":recent.iter().map(|c|c.id).collect::<Vec<_>>(),"method":"last-two-v1",
            "uncertainty":"Self-reported support. Reasoning and authorship need human review."});
        cards.push(card);
    }
    // The first open dependency under the chosen goal drives the recommendation.
    // Visiting or retrying any other node stays possible.
    fn route(c: Concept, ready: &[bool]) -> Option<Concept> {
        c.requires()
            .iter()
            .find_map(|p| route(*p, ready))
            .or_else(|| (!ready[c as usize]).then_some(c))
    }
    let next = route(goal, &ready).unwrap_or(goal);
    let records: Vec<_> = checks
        .into_iter()
        .map(|c| {
            let mut row = c.record;
            row["disputed"] = json!(c.disputed);
            row["reflected"] = json!(c.reflected);
            row
        })
        .collect();
    Ok(
        json!({"book":book,"goal":goal,"next":next,"concepts":cards,"observations":records,
        "authority":"local-draft","full":book.revision==LIMIT,"course":SCHEMA}),
    )
}

pub fn evaluate(input: &str) -> Result<String> {
    if input.len() > INPUT_LIMIT {
        return Err("Maximum request size is 512 KiB.");
    }
    let Request { mut book, action } =
        serde_json::from_str(input).map_err(|_| "Invalid learning request. Check the fields and types.")?;
    if let Some(action) = action {
        if book.revision != book.events.len() || book.revision >= LIMIT {
            return Err("Stale or full notebook. Save a copy first.");
        }
        book.events.push(action);
        book.revision += 1;
    }
    let report = replay(&book)?;
    // Keep the next request exportable, even for multibyte text.
    if report["book"].to_string().len() > INPUT_LIMIT - 8192 {
        return Err("Notebook full. Save a copy first.");
    }
    Ok(report.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn apply(report: &Value, mut event: Value) -> Value {
        event["at"] = report["book"]["revision"].clone();
        let request = json!({"book":report["book"],"action":event});
        serde_json::from_str(&evaluate(&request.to_string()).unwrap()).unwrap()
    }
    fn new() -> Value {
        serde_json::from_str(&evaluate("{}").unwrap()).unwrap()
    }
    fn attempt(concept: &str, case: usize, estimate: u32, support: &str) -> Value {
        json!({"concept":concept,"kind":"attempt","case":case,"estimate":estimate,"support":support,"note":"瓦时 = 功率 × 时间"})
    }
    #[test]
    fn graph_is_acyclic_and_all_sweeps_include_the_original() {
        for concept in ORDER {
            assert!(concept.requires().iter().all(|p| (*p as usize) < concept as usize));
            for case in 1..=LIMIT + 1 {
                let (_, answer, sweep) = concept.trial(case);
                assert_eq!(sweep["points"][2][1], answer);
                assert!(answer <= 100000);
            }
        }
    }
    #[test]
    fn solar_pathway_uses_whole_panels_and_replays_exactly() {
        let mut r = new();
        for (id, a, b) in [
            ("load", 1200, 1470),
            ("sun", 600, 2700),
            ("storage", 480, 2430),
            ("balance", 720, 0),
            ("design", 5, 2),
        ] {
            assert_eq!(r["next"], id);
            r = apply(&r, attempt(id, 1, a, "solo"));
            assert_eq!(r["next"], id);
            r = apply(&r, attempt(id, 2, b, "solo"));
        }
        assert!(
            r["concepts"]
                .as_array()
                .unwrap()
                .iter()
                .all(|c| c["inference"]["state"] == "extend")
        );
        let replay = evaluate(&json!({"book":r["book"]}).to_string()).unwrap();
        assert_eq!(replay, r.to_string());
        let r = apply(
            &r,
            json!({"kind":"challenge","concept":"sun","target":3,"note":"Help missing"}),
        );
        assert_eq!(r["next"], "sun");
        assert!(r["observations"][2]["disputed"].as_bool().unwrap());
        assert_eq!(r["observations"].as_array().unwrap().len(), 10);
    }
    #[test]
    fn hints_and_declared_support_require_fresh_practice() {
        let h = apply(&new(), json!({"kind":"hint","concept":"load","case":1}));
        let r = apply(&h, attempt("load", 1, 1200, "solo"));
        assert_eq!(r["concepts"][0]["inference"]["state"], "retry");
        let r = apply(&r, attempt("load", 2, 1470, "solo"));
        assert_eq!(r["concepts"][0]["inference"]["state"], "transfer");
        for mode in ["ai", "assisted"] {
            let r = apply(&new(), attempt("load", 1, 1200, mode));
            assert_eq!(r["concepts"][0]["inference"]["state"], "retry");
        }
    }
    #[test]
    fn conflicting_self_reports_invite_review_and_mistakes_offer_hypotheses() {
        let r = apply(&new(), attempt("load", 1, 240, "solo"));
        assert!(r["observations"][0]["probe"].as_str().unwrap().contains("watts"));
        let r = apply(&r, attempt("load", 2, 1470, "solo"));
        assert_eq!(r["concepts"][0]["inference"]["state"], "compare");
        let r = apply(&r, json!({"kind":"goal","concept":"storage"}));
        assert_eq!(r["next"], "sun");
        let r = apply(
            &r,
            json!({"kind":"reflect","concept":"load","target":2,"note":"I changed the units"}),
        );
        assert!(r["observations"][1]["reflected"].as_bool().unwrap());
        assert_eq!(r["concepts"][0]["inference"]["basis"], json!([2, 1]));
    }
    #[test]
    fn malformed_evidence_and_stale_actions_fail_closed() {
        for req in [
            json!({"grade":true}),
            json!({"action":null}),
            json!({"action":{"kind":"goal","at":1,"concept":"sun"}}),
            json!({"action":{"kind":"reflect","at":0,"concept":"load","note":"a","target":1}}),
            json!({"action":{"kind":"goal","at":0,"concept":"sun","authority":true}}),
            json!({"book":{"revision":1,"events":[],"schema":SCHEMA}}),
        ] {
            assert!(evaluate(&req.to_string()).is_err());
        }
        for (field, value) in [
            ("note", json!(" ")),
            ("note", json!("x".repeat(601))),
            ("case", json!(2)),
            ("estimate", json!(100001)),
            ("support", json!("verified")),
            ("grade", json!(true)),
        ] {
            let mut e = attempt("load", 1, 1200, "solo");
            e["at"] = json!(0);
            e[field] = value;
            assert!(evaluate(&json!({"action":e}).to_string()).is_err());
        }
        assert!(evaluate(&" ".repeat(INPUT_LIMIT + 1)).is_err());
    }
}
