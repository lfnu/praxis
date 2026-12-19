//! Reassemble model replies before the command parser sees any text.
//! Offsets count Unicode code points, including when retries split an emoji.
use std::collections::BTreeMap;

const CONFLICT: &str = "the same part of the reply arrived with different text";
const RESTART: &str = "the model started its reply over with different lines";

#[derive(Default)]
pub struct Guard {
    emitted: Vec<char>,
    received: Vec<char>,
    pending: BTreeMap<usize, Vec<char>>,
    pub attempt: i64,
    pub repeats: usize,
    pub reordered: usize,
    pub restarts: usize,
    pub diverged: Option<&'static str>,
}

impl Guard {
    pub fn missing(&self) -> usize {
        self.pending.len()
    }

    /// Only needed to hand off a stream containing non-Unicode Python values.
    pub fn snapshot(&self) -> (String, BTreeMap<usize, String>) {
        (
            self.received.iter().collect(),
            self.pending.iter().map(|(&k, v)| (k, v.iter().collect())).collect(),
        )
    }

    fn stop(&mut self, why: &'static str) -> String {
        self.diverged = Some(why);
        self.pending.clear();
        String::new()
    }

    fn join(&mut self, start: usize, chunk: &[char]) -> bool {
        let overlap = (self.received.len() - start).min(chunk.len());
        if self.received[start..start + overlap] != chunk[..overlap] {
            return false;
        }
        self.received.extend_from_slice(&chunk[overlap..]);
        true
    }

    pub fn feed(&mut self, text: &str, position: Option<(i64, i64)>, limit: usize) -> String {
        if self.diverged.is_some() {
            return String::new();
        }
        let mut verified = self.received.len();
        if let Some((offset, attempt)) = position {
            if attempt < self.attempt {
                self.repeats += 1;
                return String::new();
            }
            if attempt > self.attempt {
                self.attempt = attempt;
                self.restarts += 1;
                self.received.clear();
                self.pending.clear();
                verified = 0;
            }
            let Ok(start) = usize::try_from(offset) else {
                return self.stop("a chunk with a negative offset");
            };
            let chars: Vec<char> = text.chars().collect();
            if start > self.received.len() {
                if let Some(earlier) = self.pending.get(&start) {
                    if *earlier != chars {
                        return self.stop(CONFLICT);
                    }
                    self.repeats += 1;
                } else if self.pending.len() >= limit {
                    return self.stop("too many chunks out of order");
                } else {
                    self.pending.insert(start, chars);
                    self.reordered += 1;
                }
                return String::new();
            }
            if !self.join(start, &chars) {
                return self.stop(CONFLICT);
            }
            if self.received.len() == verified {
                self.repeats += 1;
                return String::new();
            }
            while let Some((&next, _)) = self.pending.first_key_value() {
                if next > self.received.len() {
                    break;
                }
                let (_, part) = self.pending.pop_first().expect("pending entry");
                if !self.join(next, &part) {
                    return self.stop(CONFLICT);
                }
            }
        } else {
            // An unpositioned repeat may be intentional.
            self.received.extend(text.chars());
        }
        let end = self.emitted.len().min(self.received.len());
        if self.received[verified..end] != self.emitted[verified..end] {
            return self.stop(RESTART);
        }
        let fresh = &self.received[end..];
        self.emitted.extend_from_slice(fresh);
        fresh.iter().collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_emit_a_verified_suffix() {
        let mut g = Guard::default();
        assert_eq!(g.feed("ab", Some((1, 0)), 256), "");
        assert_eq!(g.feed("📚a", Some((0, 0)), 256), "📚ab");
        assert_eq!(g.feed("📚", Some((0, 1)), 256), "");
        assert_eq!(g.feed("ab!", Some((1, 1)), 256), "!");
        assert_eq!(g.feed("📚ax", Some((0, 2)), 256), "");
        assert_eq!(g.diverged, Some(RESTART));
        assert_eq!(g.feed("ignore", None, 256), "");
    }

    #[test]
    fn conflicting_overlap_after_a_gap_emits_nothing() {
        let mut g = Guard::default();
        g.feed("cat", Some((2, 0)), 256);
        assert_eq!(g.feed("abdog", Some((0, 0)), 256), "");
        assert_eq!(g.diverged, Some(CONFLICT));
        assert_eq!(g.missing(), 0);
    }
}
