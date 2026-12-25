use std::arch::x86_64::*;

const N: usize = 2000;

#[target_feature(enable = "avx512f,avx512dq,avx512vl")]
fn mul(v: &[f64; N], out: &mut [f64; N], transposed: bool) {
    let iota = _mm256_setr_epi32(0, 1, 2, 3, 4, 5, 6, 7);
    let one = _mm256_set1_epi32(1);
    let fone = _mm512_set1_pd(1.0);
    for i0 in (0..N).step_by(32) {
        let mut acc = [_mm512_setzero_pd(); 4];
        for j in 0..N {
            let x = _mm512_set1_pd(v[j]);
            let vj = _mm256_set1_epi32(j as i32);
            for k in 0..4 {
                let i = _mm256_add_epi32(_mm256_set1_epi32((i0 + 8 * k) as i32), iota);
                let s = _mm256_add_epi32(i, vj);
                let t = _mm256_srli_epi32::<1>(_mm256_mullo_epi32(s, _mm256_add_epi32(s, one)));
                let a = _mm256_add_epi32(_mm256_add_epi32(t, if transposed { vj } else { i }), one);
                let y = _mm512_cvtepi32_pd(a);
                let r = _mm512_rcp14_pd(y);
                let e = _mm512_fnmadd_pd(y, r, fone);
                let r = _mm512_fmadd_pd(r, _mm512_fmadd_pd(e, e, e), r);
                let q = _mm512_mul_pd(x, r);
                let q = _mm512_fmadd_pd(_mm512_fnmadd_pd(q, y, x), r, q);
                acc[k] = _mm512_add_pd(acc[k], q);
            }
        }
        let mut t = [0.0; 32];
        for k in 0..4 {
            unsafe { _mm512_storeu_pd(t.as_mut_ptr().add(8 * k), acc[k]) };
        }
        let n = 32.min(N - i0);
        out[i0..i0 + n].copy_from_slice(&t[..n]);
    }
}

fn main() {
    let (mut u, mut v, mut t) = ([1.0; N], [0.0; N], [0.0; N]);
    for _ in 0..10 {
        unsafe {
            mul(&u, &mut t, false);
            mul(&t, &mut v, true);
            mul(&v, &mut t, false);
            mul(&t, &mut u, true);
        }
    }
    let uv: f64 = u.iter().zip(&v).map(|(a, b)| a * b).sum();
    let vv: f64 = v.iter().map(|x| x * x).sum();
    println!("{:.9}", (uv / vv).sqrt());
}
