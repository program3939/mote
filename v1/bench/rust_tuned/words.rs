use std::collections::HashMap;
use std::hash::{BuildHasherDefault, Hasher};
use std::io::Read;

#[derive(Default)]
struct Fx(u64);

impl Fx {
    fn add(&mut self, x: u64) {
        self.0 = (self.0.rotate_left(5) ^ x).wrapping_mul(0x517cc1b727220a95);
    }
}

impl Hasher for Fx {
    fn write(&mut self, mut b: &[u8]) {
        while let Some((head, rest)) = b.split_first_chunk::<8>() {
            self.add(u64::from_le_bytes(*head));
            b = rest;
        }
        if let Some((head, rest)) = b.split_first_chunk::<4>() {
            self.add(u32::from_le_bytes(*head) as u64);
            b = rest;
        }
        for &x in b {
            self.add(x as u64);
        }
    }
    fn finish(&self) -> u64 {
        self.0.rotate_left(26)
    }
}

fn main() {
    let mut input = Vec::new();
    std::io::stdin().lock().read_to_end(&mut input).unwrap();
    let mut counts: HashMap<&[u8], u64, BuildHasherDefault<Fx>> = HashMap::default();
    for w in input.split(|c| *c <= b' ').filter(|w| !w.is_empty()) {
        *counts.entry(w).or_default() += 1;
    }
    let mut v: Vec<_> = counts.into_iter().collect();
    let key = |a: &(&[u8], u64), b: &(&[u8], u64)| b.1.cmp(&a.1).then(a.0.cmp(b.0));
    if v.len() > 10 {
        v.select_nth_unstable_by(10, key);
        v.truncate(10);
    }
    v.sort_unstable_by(key);
    for (w, c) in v {
        println!("{} {c}", String::from_utf8_lossy(w));
    }
}
