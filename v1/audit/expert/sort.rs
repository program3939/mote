use std::io::Read;

fn ints() -> Vec<i64> {
    let mut input = std::io::stdin().lock();
    let mut buf = vec![0u8; 1 << 16];
    let (mut out, mut v, mut neg, mut digits) = (vec![], 0i64, false, false);
    loop {
        let n = input.read(&mut buf).unwrap();
        if n == 0 {
            break;
        }
        for &c in &buf[..n] {
            let d = c.wrapping_sub(b'0');
            if d <= 9 {
                v = v * 10 + d as i64;
                digits = true;
            } else {
                if digits {
                    out.push(if neg { -v } else { v });
                }
                v = 0;
                digits = false;
                neg = c == b'-';
            }
        }
    }
    if digits {
        out.push(if neg { -v } else { v });
    }
    out
}

fn radix_sort(a: &mut Vec<i64>) {
    let (Some(&lo), Some(&hi)) = (a.iter().min(), a.iter().max()) else {
        return;
    };
    let span = (hi as u64).wrapping_sub(lo as u64);
    if span > u32::MAX as u64 {
        return a.sort_unstable();
    }
    let mut hist = [[0u32; 2048]; 3];
    let mut x: Vec<u32> = Vec::with_capacity(a.len());
    for &v in &*a {
        let k = v.wrapping_sub(lo) as u32;
        hist[0][k as usize & 2047] += 1;
        hist[1][k as usize >> 11 & 2047] += 1;
        hist[2][k as usize >> 22] += 1;
        x.push(k);
    }
    let mut y = vec![0u32; x.len()];
    for (p, h) in hist.iter_mut().enumerate() {
        let mut sum = 0;
        for c in h.iter_mut() {
            sum += std::mem::replace(c, sum);
        }
        for &k in &x {
            let slot = &mut h[k as usize >> (11 * p) & 2047];
            y[*slot as usize] = k;
            *slot += 1;
        }
        std::mem::swap(&mut x, &mut y);
    }
    for (d, k) in a.iter_mut().zip(x) {
        *d = lo.wrapping_add(k as i64);
    }
}

fn main() {
    let mut a = ints();
    radix_sort(&mut a);
    let s: i64 = a
        .iter()
        .enumerate()
        .map(|(i, x)| if i % 2 == 1 { *x } else { -x })
        .sum();
    println!("{s}");
}
