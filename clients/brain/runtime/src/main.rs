//! Read one bounded JSON request on stdin. No model, network or desktop.
use _praxis_engine::review::{MAX_BYTES, review};
use std::io::{self, Read};
use std::process::ExitCode;

fn main() -> ExitCode {
    let mut input = String::new();
    let result = io::stdin()
        .take(MAX_BYTES as u64 + 1)
        .read_to_string(&mut input)
        .map_err(|_| "Expected UTF-8 JSON")
        .and_then(|_| review(&input));
    match result {
        Ok(report) => {
            println!("{report}");
            ExitCode::SUCCESS
        }
        Err(reason) => {
            eprintln!("{reason}");
            ExitCode::from(2)
        }
    }
}
