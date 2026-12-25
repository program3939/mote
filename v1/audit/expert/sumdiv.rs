fn main() {
    let s: u64 = (0..1_000_000_000u32)
        .filter(|x| x % 3 == 0 || x % 5 == 0)
        .map(u64::from)
        .sum();
    println!("{s}");
}
