//! Pure, in-memory operations shared by the Python adapter and the review CLI.
pub mod instant;
#[cfg(feature = "python")]
mod python;
pub mod recognize;
pub mod resolve;
pub mod review;
pub mod stream;

use praxis_gate::Command as GateCommand;
use serde_json::{Map, Value};

/// Project only the fields the deterministic gate reads.
fn gate_command(verb: &str, args: &Map<String, Value>) -> GateCommand {
    GateCommand {
        verb: verb.into(),
        key: args.get("key").and_then(Value::as_str).map(String::from),
        keys: args
            .get("keys")
            .and_then(Value::as_array)
            .map(|v| v.iter().filter_map(Value::as_str).map(String::from).collect()),
        text: args.get("text").and_then(Value::as_str).map(String::from),
        modifier: args.get("modifier").and_then(Value::as_bool),
    }
}
