#![no_std]
#![no_main]
extern crate alloc;
include!("../../shim.rs");
fn main() {
    let n = 2000;
    let mut total = 0u64;
    for y in 0..n {
        for x in 0..n {
            let cr = 2.0 * x as f64 / n as f64 - 1.5;
            let ci = 2.0 * y as f64 / n as f64 - 1.0;
            let (mut a, mut b) = (0.0, 0.0);
            let mut i = 0;
            while i < 200 && a * a + b * b < 4.0 {
                (a, b) = (a * a - b * b + cr, 2.0 * a * b + ci);
                i += 1;
            }
            total += i;
        }
    }
    { num(total as i64); text("\n"); }
}
