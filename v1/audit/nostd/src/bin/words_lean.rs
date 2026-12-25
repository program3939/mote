#![no_std]
#![no_main]
extern crate alloc;
include!("../../shim.rs");
use self::std::collections::HashMap;

fn main() {
    let input = std::io::read_to_string(std::io::stdin()).unwrap();
    let mut counts: HashMap<&str, u64> = HashMap::default();
    for w in input.split_whitespace() {
        *counts.entry(w).or_default() += 1;
    }
    let mut v: Vec<_> = counts.into_iter().collect();
    v.sort_unstable_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(b.0)));
    for (w, c) in v.iter().take(10) {
        { text(w); text(" "); num(*c as i64); text("\n"); }
    }
}
