#![no_std]
#![no_main]
extern crate alloc;
include!("../../shim.rs");
fn fib(n: u64) -> u64 {
    if n < 2 { n } else { fib(n - 1) + fib(n - 2) }
}

fn main() {
    { num((fib(42)) as i64); text("\n"); }
}
