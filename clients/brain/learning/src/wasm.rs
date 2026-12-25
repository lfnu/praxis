//! Single-threaded browser adapter. The host writes into a fixed input buffer,
//! calls run, then copies output before the next call. No imported capabilities.
use super::{INPUT_LIMIT, evaluate};
use std::cell::RefCell;

thread_local! {
    static INPUT: RefCell<Vec<u8>> = RefCell::new(vec![0;INPUT_LIMIT]);
    static OUTPUT: RefCell<String> = const {RefCell::new(String::new())};
}

#[unsafe(no_mangle)]
pub extern "C" fn input() -> *mut u8 {
    INPUT.with_borrow_mut(|v| v.as_mut_ptr())
}

#[unsafe(no_mangle)]
pub extern "C" fn run(size: usize) -> *const u8 {
    let value = INPUT
        .with_borrow(|v| {
            v.get(..size)
                .and_then(|bytes| std::str::from_utf8(bytes).ok())
                .ok_or("Invalid input.")
                .and_then(evaluate)
        })
        .unwrap_or_else(|e| serde_json::json!({"error":e}).to_string());
    OUTPUT.with_borrow_mut(|s| {
        *s = value;
        s.as_ptr()
    })
}

#[unsafe(no_mangle)]
pub extern "C" fn length() -> usize {
    OUTPUT.with_borrow(|s| s.len())
}
