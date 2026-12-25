#![no_std]
#![no_main]
extern crate alloc;
include!("../../shim.rs");
fn main() {
    let input = std::io::read_to_string(std::io::stdin()).unwrap();
    let mut lines = input.lines();
    let a = lines.next().unwrap().as_bytes();
    let b = lines.next().unwrap().as_bytes();
    let mut row: Vec<u32> = (0..=b.len() as u32).collect();
    for (i, x) in a.iter().enumerate() {
        let mut diag = row[0];
        row[0] = i as u32 + 1;
        for (j, y) in b.iter().enumerate() {
            let sub = diag + (x != y) as u32;
            diag = row[j + 1];
            row[j + 1] = sub.min(diag + 1).min(row[j] + 1);
        }
    }
    { num((row[b.len()]) as i64); text("\n"); }
}
