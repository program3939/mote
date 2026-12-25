#![no_std]
#![no_main]
extern crate alloc;
include!("../../shim.rs");
const M: u32 = (1 << 13) - 1;

fn solve(cols: u32, l: u32, r: u32) -> u64 {
    if cols == M {
        return 1;
    }
    let mut free = M & !(cols | l | r);
    let mut count = 0;
    while free != 0 {
        let bit = free & free.wrapping_neg();
        free -= bit;
        count += solve(cols | bit, (l | bit) << 1, (r | bit) >> 1);
    }
    count
}

fn main() {
    { num((solve(0, 0, 0)) as i64); text("\n"); }
}
