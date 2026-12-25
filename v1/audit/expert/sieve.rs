// segmented, odd numbers only
fn main() {
    const N: usize = 100_000_000;
    const SEG: usize = 1 << 15;
    let r = N.isqrt();
    let mut small = vec![true; r + 1];
    let mut primes: Vec<(usize, usize)> = vec![];
    for i in (3..=r).step_by(2) {
        if small[i] {
            primes.push((i, i * i / 2));
            for j in (i * i..=r).step_by(2 * i) {
                small[j] = false;
            }
        }
    }
    let half = N.div_ceil(2);
    let mut seg = [1u8; SEG];
    let mut count = 0;
    for lo in (0..half).step_by(SEG) {
        let len = SEG.min(half - lo);
        seg.fill(1);
        for (p, next) in &mut primes {
            let mut j = *next - lo;
            while j < len {
                seg[j] = 0;
                j += *p;
            }
            *next = j + lo;
        }
        count += seg[..len].iter().map(|&x| x as u32).sum::<u32>();
    }
    println!("{count}");
}
