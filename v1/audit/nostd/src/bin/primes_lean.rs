#![no_std]
#![no_main]
extern crate alloc;
include!("../../shim.rs");
fn is_prime(n: u32) -> bool {
    (2..).take_while(|d| d * d <= n).all(|d| n % d != 0)
}

fn main() {
    let count = (2..5_000_000).filter(|&n| is_prime(n)).count();
    { num(count as i64); text("\n"); }
}
