use std::io::Read;

fn main() {
    let mut input = std::io::stdin().lock();
    let mut buf = vec![0u8; 1 << 16];
    let (mut sum, mut v, mut neg) = (0i64, 0i64, false);
    loop {
        let n = input.read(&mut buf).unwrap();
        if n == 0 {
            break;
        }
        for &c in &buf[..n] {
            let d = c.wrapping_sub(b'0');
            if d <= 9 {
                v = v * 10 + d as i64;
            } else {
                sum += if neg { -v } else { v };
                v = 0;
                neg = c == b'-';
            }
        }
    }
    sum += if neg { -v } else { v };
    println!("{sum}");
}
