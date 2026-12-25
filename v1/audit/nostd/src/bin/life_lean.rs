#![no_std]
#![no_main]
extern crate alloc;
include!("../../shim.rs");
fn main() {
    let n = 1000;
    let mut g: Vec<Vec<u8>> = (0..n)
        .map(|y| {
            (0..n)
                .map(|x| ((x * y + x + 7 * y) % 5 == 0) as u8)
                .collect()
        })
        .collect();
    for _ in 0..500 {
        let mut next = vec![vec![0u8; n]; n];
        for y in 0..n {
            let up = &g[(y + n - 1) % n];
            let mid = &g[y];
            let down = &g[(y + 1) % n];
            for x in 0..n {
                let l = (x + n - 1) % n;
                let r = (x + 1) % n;
                let s =
                    up[l] + up[x] + up[r] + mid[l] + mid[x] + mid[r] + down[l] + down[x] + down[r];
                next[y][x] = (s == 3 || s == 4 && mid[x] == 1) as u8;
            }
        }
        g = next;
    }
    { num((g.iter().flatten().map(|&c| c as u32).sum::<u32>()) as i64); text("\n"); }
}
