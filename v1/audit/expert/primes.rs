// trial division, 16 divisors at once; f32 is exact here because n < 2^24 and the remainder uses fma
use std::arch::x86_64::*;

#[target_feature(enable = "avx512f")]
fn is_prime(n: u32) -> bool {
    let r = n.isqrt();
    let v = _mm512_set1_ps(n as f32);
    let mut d = _mm512_setr_ps(
        2., 3., 4., 5., 6., 7., 8., 9., 10., 11., 12., 13., 14., 15., 16., 17.,
    );
    let step = _mm512_set1_ps(16.0);
    let max = _mm512_set1_ps(r as f32);
    let mut k = 2;
    while k <= r {
        let q = _mm512_roundscale_ps::<{ _MM_FROUND_TO_NEAREST_INT | _MM_FROUND_NO_EXC }>(
            _mm512_div_ps(v, d),
        );
        let hit = _mm512_cmp_ps_mask::<_CMP_EQ_OQ>(_mm512_fnmadd_ps(q, d, v), _mm512_setzero_ps());
        if hit & _mm512_cmp_ps_mask::<_CMP_LE_OQ>(d, max) != 0 {
            return false;
        }
        d = _mm512_add_ps(d, step);
        k += 16;
    }
    true
}

fn main() {
    println!(
        "{}",
        (2..5_000_000)
            .filter(|&n| n % 2 != 0 && n % 3 != 0 || n < 4)
            .filter(|&n| unsafe { is_prime(n) })
            .count()
    );
}
