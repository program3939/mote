// same data structure as audit/holdout/lru.mo: linked list in index tables, direct key lookup
fn main() {
    let a: Vec<usize> = std::env::args().skip(1).map(|x| x.parse().unwrap()).collect();
    let (s, n) = (a[0], a[1]);
    let m = s * 10;
    let mut at = vec![0u32; m];
    let (mut next, mut prev, mut key) = (vec![0u32; s + 1], vec![0u32; s + 1], vec![0u32; s + 1]);
    let (mut x, mut y, mut used, mut hit) = (0u32, 1u32, 0u32, 0);
    let lcg = |v: u32| v.wrapping_mul(1103515245).wrapping_add(12345) % (1 << 31);
    let push = |next: &mut [u32], prev: &mut [u32], e: u32| {
        let t = prev[0];
        next[t as usize] = e;
        prev[e as usize] = t;
        next[e as usize] = 0;
        prev[0] = e;
    };
    let pull = |next: &mut [u32], prev: &mut [u32], e: u32| {
        let (p, q) = (prev[e as usize], next[e as usize]);
        next[p as usize] = q;
        prev[q as usize] = p;
    };
    for _ in 0..n {
        x = lcg(x);
        let k = x as usize % m;
        let mut e = at[k];
        if e != 0 {
            pull(&mut next, &mut prev, e);
        } else {
            if (used as usize) < s {
                used += 1;
                e = used;
            } else {
                e = next[0];
                at[key[e as usize] as usize] = 0;
                pull(&mut next, &mut prev, e);
            }
            key[e as usize] = k as u32;
            at[k] = e;
        }
        push(&mut next, &mut prev, e);
        y = lcg(y);
        let e = at[y as usize % m];
        if e != 0 {
            hit += 1;
            pull(&mut next, &mut prev, e);
            push(&mut next, &mut prev, e);
        }
    }
    println!("{hit}\n{}", n - hit);
}
