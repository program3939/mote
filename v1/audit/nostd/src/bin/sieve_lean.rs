#![no_std]
#![no_main]
extern crate alloc;
include!("../../shim.rs");
fn main() {
    let n = 100_000_000usize;
    let mut sieve = vec![true; n + 1];
    sieve[0] = false;
    sieve[1] = false;
    let mut i = 2;
    while i * i <= n {
        if sieve[i] {
            for j in (i * i..=n).step_by(i) {
                sieve[j] = false;
            }
        }
        i += 1;
    }
    { num((sieve.iter().filter(|&&p| p).count()) as i64); text("\n"); }
}
