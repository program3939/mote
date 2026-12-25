use std::arch::x86_64::*;

#[target_feature(enable = "avx512f,avx512dq,avx512vl")]
fn best(limit: i64) -> i64 {
    let one = _mm512_set1_epi64(1);
    let iota = _mm512_setr_epi64(0, 1, 2, 3, 4, 5, 6, 7);
    let lim = _mm512_set1_epi64(limit);
    let mut next = 1i64;
    let mut idx = [_mm512_set1_epi64(limit); 4];
    let (mut n, mut c) = ([one; 4], [_mm512_setzero_si512(); 4]);
    let (mut top, mut at) = ([_mm512_set1_epi64(-1); 4], [lim; 4]);
    loop {
        let mut live = 0u32;
        for k in 0..4 {
            let done = _mm512_cmple_epi64_mask(n[k], one);
            if done.count_ones() >= 2 || next >= limit {
                let valid = _mm512_mask_cmplt_epi64_mask(done, idx[k], lim);
                let better = _mm512_mask_cmpgt_epi64_mask(valid, c[k], top[k]);
                top[k] = _mm512_mask_mov_epi64(top[k], better, c[k]);
                at[k] = _mm512_mask_mov_epi64(at[k], better, idx[k]);
                let new = _mm512_add_epi64(
                    _mm512_set1_epi64(next),
                    _mm512_maskz_expand_epi64(done, iota),
                );
                next += done.count_ones() as i64;
                idx[k] = _mm512_mask_mov_epi64(idx[k], done, new);
                n[k] = _mm512_mask_mov_epi64(n[k], done, new);
                n[k] = _mm512_mask_mov_epi64(n[k], _mm512_cmpge_epi64_mask(idx[k], lim), one);
                c[k] = _mm512_mask_mov_epi64(c[k], done, _mm512_setzero_si512());
            }
            let run = _mm512_cmpgt_epi64_mask(n[k], one);
            live |= (run | _mm512_cmplt_epi64_mask(idx[k], lim)) as u32;
            let odd = _mm512_test_epi64_mask(n[k], one);
            let up = _mm512_add_epi64(_mm512_add_epi64(n[k], one), _mm512_slli_epi64::<1>(n[k]));
            let stepped = _mm512_mask_mov_epi64(_mm512_srli_epi64::<1>(n[k]), odd, up);
            n[k] = _mm512_mask_mov_epi64(n[k], run, stepped);
            c[k] = _mm512_mask_add_epi64(c[k], run, c[k], one);
        }
        if live == 0 && next >= limit {
            break;
        }
    }
    let mut r = (-1, 0);
    for k in 0..4 {
        let (mut t, mut a) = ([0i64; 8], [0i64; 8]);
        unsafe {
            _mm512_storeu_si512(t.as_mut_ptr().cast(), top[k]);
            _mm512_storeu_si512(a.as_mut_ptr().cast(), at[k]);
        }
        for l in 0..8 {
            if t[l] > r.0 || t[l] == r.0 && a[l] < r.1 {
                r = (t[l], a[l]);
            }
        }
    }
    r.1
}

fn main() {
    println!("{}", unsafe { best(3_000_000) });
}
