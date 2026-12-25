fn main() {
    let input = std::io::read_to_string(std::io::stdin()).unwrap();
    let mut a: Vec<i64> = input
        .split_whitespace()
        .map(|x| x.parse().unwrap())
        .collect();
    a.sort_unstable();
    println!("{}", a[a.len() / 2]);
}
