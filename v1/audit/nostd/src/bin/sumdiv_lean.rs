#![no_std]
#![no_main]
extern crate alloc;
include!("../../shim.rs");
fn main() {
    let s: u64 = (0..1_000_000_000u64)
        .filter(|x| x % 3 == 0 || x % 5 == 0)
        .sum();
    { num(s as i64); text("\n"); }
}
