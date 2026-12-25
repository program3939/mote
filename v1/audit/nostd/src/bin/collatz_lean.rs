#![no_std]
#![no_main]
extern crate alloc;
include!("../../shim.rs");
fn steps(mut n: u64) -> u32 {
    let mut c = 0;
    while n > 1 {
        n = if n % 2 == 1 { 3 * n + 1 } else { n / 2 };
        c += 1;
    }
    c
}

fn main() {
    let best = (1..3_000_000u64).rev().max_by_key(|&n| steps(n)).unwrap();
    { num(best as i64); text("\n"); }
}
