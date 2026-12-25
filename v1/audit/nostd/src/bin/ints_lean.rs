#![no_std]
#![no_main]
extern crate alloc;
include!("../../shim.rs");
fn main() {
    let input = std::io::read_to_string(std::io::stdin()).unwrap();
    let sum: i64 = input
        .split_whitespace()
        .map(|x| x.parse::<i64>().unwrap())
        .sum();
    { num(sum as i64); text("\n"); }
}
