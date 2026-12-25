use std::io::Read;

fn ints() -> Vec<i64> {
    let mut input = std::io::stdin().lock();
    let mut buf = vec![0u8; 1 << 16];
    let (mut out, mut v, mut neg, mut digits) = (vec![], 0i64, false, false);
    loop {
        let n = input.read(&mut buf).unwrap();
        if n == 0 {
            break;
        }
        for &c in &buf[..n] {
            let d = c.wrapping_sub(b'0');
            if d <= 9 {
                v = v * 10 + d as i64;
                digits = true;
            } else {
                if digits {
                    out.push(if neg { -v } else { v });
                }
                v = 0;
                digits = false;
                neg = c == b'-';
            }
        }
    }
    if digits {
        out.push(if neg { -v } else { v });
    }
    out
}

fn main() {
    let mut a = ints();
    let k = a.len() / 2;
    println!("{}", a.select_nth_unstable(k).1);
}
