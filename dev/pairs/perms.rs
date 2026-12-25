fn go(a:&mut Vec<i64>,k:usize)->i64{ if k==a.len() {return (a[0]<a[a.len()-1]&&a[3]>a[4]) as i64;} let mut n=0; for i in k..a.len() { a.swap(k,i); n+=go(a,k+1); a.swap(k,i); } n }
fn main(){ println!("{}",go(&mut (0..10).collect(),0)); }
