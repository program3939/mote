use std::arch::x86_64::*;

const N: usize = 2000;
const K: usize = 4;

#[target_feature(enable = "avx512f,avx512dq")]
fn row(y: usize) -> u64 {
    let n = N as f64;
    let ci = _mm512_set1_pd(2.0 * y as f64 / n - 1.0);
    let four = _mm512_set1_pd(4.0);
    let two = _mm512_set1_pd(2.0);
    let one = _mm512_set1_epi64(1);
    let mut total = 0;
    for x0 in (0..N).step_by(8 * K) {
        let mut cr = [_mm512_setzero_pd(); K];
        let mut mask = [0u8; K];
        for k in 0..K {
            let mut t = [0.0; 8];
            for l in 0..8 {
                let x = x0 + 8 * k + l;
                t[l] = 2.0 * x as f64 / n - 1.5;
                mask[k] |= ((x < N) as u8) << l;
            }
            cr[k] = unsafe { _mm512_loadu_pd(t.as_ptr()) };
        }
        let mut a = [_mm512_setzero_pd(); K];
        let mut b = [_mm512_setzero_pd(); K];
        let mut c = [_mm512_setzero_si512(); K];
        for _ in 0..200 {
            let mut any = 0;
            for k in 0..K {
                let aa = _mm512_mul_pd(a[k], a[k]);
                let bb = _mm512_mul_pd(b[k], b[k]);
                mask[k] =
                    _mm512_mask_cmp_pd_mask::<_CMP_LT_OQ>(mask[k], _mm512_add_pd(aa, bb), four);
                c[k] = _mm512_mask_add_epi64(c[k], mask[k], c[k], one);
                b[k] = _mm512_add_pd(_mm512_mul_pd(_mm512_mul_pd(two, a[k]), b[k]), ci);
                a[k] = _mm512_add_pd(_mm512_sub_pd(aa, bb), cr[k]);
                any |= mask[k];
            }
            if any == 0 {
                break;
            }
        }
        for v in c {
            total += _mm512_reduce_add_epi64(v) as u64;
        }
    }
    total
}

fn main() {
    let total: u64 = (0..N).map(|y| unsafe { row(y) }).sum();
    println!("{total}");
}
