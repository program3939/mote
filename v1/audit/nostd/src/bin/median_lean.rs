#![no_std]
#![no_main]
extern crate alloc;
include!("../../shim.rs");
fn main() {
    let input = std::io::read_to_string(std::io::stdin()).unwrap();
    let mut a: Vec<i64> = input
        .split_whitespace()
        .map(|x| x.parse().unwrap())
        .collect();
    a.sort_unstable();
    { num((a[a.len() / 2]) as i64); text("\n"); }
}
