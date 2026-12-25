#![no_std]
#![no_main]
extern crate alloc;
include!("../../shim.rs");
fn main() {
    let n = 1000;
    let mut a = vec![0.0f64; n * n];
    let mut b = vec![0.0f64; n * n];
    for i in 0..n {
        for j in 0..n {
            a[i * n + j] = (i * j % 7) as f64 + 0.5;
            b[i * n + j] = ((i + 2 * j) % 5) as f64 - 0.25;
        }
    }
    let mut c = vec![0.0f64; n * n];
    for i in 0..n {
        let row = &mut c[i * n..(i + 1) * n];
        for k in 0..n {
            let x = a[i * n + k];
            for (r, y) in row.iter_mut().zip(&b[k * n..(k + 1) * n]) {
                *r += x * y;
            }
        }
    }
    { flt(c.iter().sum::<f64>()); text("\n"); }
}
