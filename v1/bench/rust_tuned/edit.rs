/// Myers' bit-parallel edit distance (block version, Hyyrö 2003)
fn distance(a: &[u8], b: &[u8]) -> usize {
    let words = a.len().div_ceil(64);
    let mut peq = vec![0u64; 256 * words];
    for (i, &c) in a.iter().enumerate() {
        peq[c as usize * words + i / 64] |= 1 << (i % 64);
    }
    let mut vp = vec![!0u64; words];
    let mut vn = vec![0u64; words];
    let last = 1u64 << ((a.len() - 1) % 64);
    let mut score = a.len();
    for &c in b {
        let eq = &peq[c as usize * words..][..words];
        let (mut ph_in, mut mh_in) = (1u64, 0u64);
        for w in 0..words {
            let (pv, mv) = (vp[w], vn[w]);
            let e = eq[w] | mh_in;
            let xv = eq[w] | mv;
            let xh = ((e & pv).wrapping_add(pv) ^ pv) | e;
            let ph = mv | !(xh | pv);
            let mh = pv & xh;
            if w == words - 1 {
                score += (ph & last != 0) as usize;
                score -= (mh & last != 0) as usize;
            }
            let ph_out = ph >> 63;
            let mh_out = mh >> 63;
            let ph = ph << 1 | ph_in;
            let mh = mh << 1 | mh_in;
            vp[w] = mh | !(xv | ph);
            vn[w] = ph & xv;
            (ph_in, mh_in) = (ph_out, mh_out);
        }
    }
    score
}

fn main() {
    let input = std::io::read_to_string(std::io::stdin()).unwrap();
    let mut lines = input.lines();
    let a = lines.next().unwrap().as_bytes();
    let b = lines.next().unwrap().as_bytes();
    println!("{}", distance(a, b));
}
