//! Local grounding of spoken targets. Return the index of an original
//! candidate, never a reconstructed element or an authority to click it.
use praxis_pycompat::text::lower;
use std::collections::{HashMap, HashSet};

pub type Candidate = (String, String, bool, bool, f64, f64);

fn words(text: &str) -> Vec<String> {
    lower(text)
        .split(|c: char| !c.is_ascii_lowercase() && !c.is_ascii_digit())
        .filter(|w| !w.is_empty())
        .map(|w| {
            if w.len() > 3 && w.ends_with('s') && !w.ends_with("ss") {
                &w[..w.len() - 1]
            } else {
                w
            }
            .to_owned()
        })
        .collect()
}

/// The vocabulary is shared with the reference path, so new roles apply
/// immediately. A stable tie retains accessibility traversal order.
pub fn resolve(
    target: &str,
    candidates: Vec<Candidate>,
    threshold: f64,
    role_words: HashMap<String, HashSet<String>>,
    ordinals: HashMap<String, i64>,
    stop: HashSet<String>,
    interactive: HashSet<String>,
) -> Option<(usize, f64)> {
    let mut roles = HashSet::new();
    let mut ordinal = None;
    let mut content = Vec::new();
    for w in words(target) {
        if let Some(&n) = ordinals.get(&w) {
            ordinal.get_or_insert(n);
        } else if let Some(r) = role_words.get(&w) {
            roles.extend(r.iter().cloned());
        } else if !stop.contains(&w) {
            content.push(w);
        }
    }
    let mut scored = Vec::new();
    let mut best: f64 = 0.0;
    for (i, (label, role, visible, _, _, _)) in candidates.iter().enumerate() {
        if !visible {
            continue;
        }
        let mut score = if content.is_empty() {
            if roles.is_empty() { 0.0 } else { 0.6 }
        } else {
            let tokens = words(label);
            let hits = content
                .iter()
                .filter(|word| {
                    tokens
                        .iter()
                        .any(|t| t == *word || t.len() > 2 && (t.starts_with(word.as_str()) || word.starts_with(t)))
                })
                .count();
            hits as f64 / content.len() as f64
        };
        if !roles.is_empty() {
            score = if roles.contains(role) { score + 0.3 } else { score * 0.5 };
        }
        if role == "AXStaticText" {
            score *= 0.8;
        } else if !interactive.contains(role) {
            score *= 0.6;
        }
        score = score.min(1.0);
        if score > 0.0 {
            best = best.max(score);
            scored.push((i, score));
        }
    }
    if best < threshold {
        return None;
    }
    let Some(n) = ordinal else {
        return scored.into_iter().rev().max_by(|&(i, a), &(j, b)| {
            let left = &candidates[i];
            let right = &candidates[j];
            a.total_cmp(&b)
                .then(left.3.cmp(&right.3))
                .then_with(|| right.5.partial_cmp(&left.5).unwrap_or(std::cmp::Ordering::Equal))
        });
    };
    scored.retain(|(_, s)| *s >= best - 0.15);
    let mut counts = HashMap::new();
    for &(i, _) in &scored {
        *counts.entry(&candidates[i].1).or_insert(0usize) += 1;
    }
    let role = scored
        .iter()
        .rev()
        .map(|&(i, _)| &candidates[i].1)
        .max_by_key(|&r| (counts[r], interactive.contains(r) && r != "AXStaticText"))?;
    scored.retain(|&(i, _)| &candidates[i].1 == role);
    scored.sort_by(|&(i, _), &(j, _)| {
        let point = |k: usize| ((candidates[k].5 / 8.0).round_ties_even(), candidates[k].4);
        point(i).partial_cmp(&point(j)).unwrap_or(std::cmp::Ordering::Equal)
    });
    let index = if n == -1 {
        scored.len() - 1
    } else {
        usize::try_from(n).ok()?.checked_sub(1)?
    };
    Some((scored.get(index)?.0, best))
}
