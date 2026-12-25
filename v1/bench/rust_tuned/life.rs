const N: usize = 1000;
const W: usize = N + 2;

fn wrap(g: &mut [u8]) {
    for y in 1..=N {
        g[y * W] = g[y * W + N];
        g[y * W + N + 1] = g[y * W + 1];
    }
    g.copy_within(N * W..(N + 1) * W, 0);
    g.copy_within(W..2 * W, (N + 1) * W);
}

fn step(g: &[u8], next: &mut [u8]) {
    for y in 1..=N {
        let up: &[u8; W] = g[(y - 1) * W..y * W].try_into().unwrap();
        let mid: &[u8; W] = g[y * W..(y + 1) * W].try_into().unwrap();
        let down: &[u8; W] = g[(y + 1) * W..(y + 2) * W].try_into().unwrap();
        let out: &mut [u8; N] = (&mut next[y * W + 1..y * W + 1 + N]).try_into().unwrap();
        for x in 0..N {
            let s = up[x]
                + up[x + 1]
                + up[x + 2]
                + mid[x]
                + mid[x + 1]
                + mid[x + 2]
                + down[x]
                + down[x + 1]
                + down[x + 2];
            out[x] = (s == 3) as u8 | ((s == 4) as u8 & mid[x + 1]);
        }
    }
}

fn main() {
    let mut g = vec![0u8; W * W];
    let mut next = vec![0u8; W * W];
    for y in 0..N {
        for x in 0..N {
            g[(y + 1) * W + x + 1] = ((x * y + x + 7 * y) % 5 == 0) as u8;
        }
    }
    for _ in 0..500 {
        wrap(&mut g);
        step(&g, &mut next);
        std::mem::swap(&mut g, &mut next);
    }
    let total: u32 = (1..=N)
        .flat_map(|y| &g[y * W + 1..y * W + 1 + N])
        .map(|&c| c as u32)
        .sum();
    println!("{total}");
}
