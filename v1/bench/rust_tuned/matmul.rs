use std::arch::x86_64::*;

const N: usize = 1000;

/// 6 x 32 register block: c[i..i+6][j..j+32] = sum_k a[i][k] * b[k][j]
#[target_feature(enable = "avx512f")]
fn kernel(a: &[f64], b: &[f64], c: &mut [f64], i: usize, j: usize) {
    let mut acc = [[_mm512_setzero_pd(); 4]; 6];
    unsafe {
        for k in 0..N {
            let bp = b.as_ptr().add(k * N + j);
            let bv = [
                _mm512_loadu_pd(bp),
                _mm512_loadu_pd(bp.add(8)),
                _mm512_loadu_pd(bp.add(16)),
                _mm512_loadu_pd(bp.add(24)),
            ];
            for r in 0..6 {
                let x = _mm512_set1_pd(*a.get_unchecked((i + r) * N + k));
                for v in 0..4 {
                    acc[r][v] = _mm512_fmadd_pd(x, bv[v], acc[r][v]);
                }
            }
        }
        for r in 0..6 {
            for v in 0..4 {
                _mm512_storeu_pd(c.as_mut_ptr().add((i + r) * N + j + 8 * v), acc[r][v]);
            }
        }
    }
}

fn main() {
    let mut a = vec![0.0f64; N * N];
    let mut b = vec![0.0f64; N * N];
    for i in 0..N {
        for j in 0..N {
            a[i * N + j] = (i * j % 7) as f64 + 0.5;
            b[i * N + j] = ((i + 2 * j) % 5) as f64 - 0.25;
        }
    }
    let mut c = vec![0.0f64; N * N];
    for j in (0..N).step_by(32) {
        for i in (0..N).step_by(6) {
            unsafe { kernel(&a, &b, &mut c, i.min(N - 6), j.min(N - 32)) };
        }
    }
    println!("{:.9}", c.iter().sum::<f64>());
}
