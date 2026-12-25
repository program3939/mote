fn main() {
    println!("{}", (0..42).fold((0u64, 1), |(a, b), _| (b, a + b)).0);
}
