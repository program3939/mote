#![no_std]
#![no_main]
extern crate alloc;
include!("../../shim.rs");
fn a(i: usize, j: usize) -> f64 {
    ((i + j) * (i + j + 1) / 2 + i + 1) as f64
}

fn mul_av(v: &[f64]) -> Vec<f64> {
    (0..v.len())
        .map(|i| v.iter().enumerate().map(|(j, x)| x / a(i, j)).sum())
        .collect()
}

fn mul_atv(v: &[f64]) -> Vec<f64> {
    (0..v.len())
        .map(|i| v.iter().enumerate().map(|(j, x)| x / a(j, i)).sum())
        .collect()
}

fn main() {
    let n = 2000;
    let mut u = vec![1.0; n];
    let mut v = vec![0.0; n];
    for _ in 0..10 {
        v = mul_atv(&mul_av(&u));
        u = mul_atv(&mul_av(&v));
    }
    let uv: f64 = u.iter().zip(&v).map(|(a, b)| a * b).sum();
    let vv: f64 = v.iter().map(|x| x * x).sum();
    { flt((uv / vv).sqrt()); text("\n"); }
}
