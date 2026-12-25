fn ok(q:&[i64],r:usize,c:i64)->bool{ for i in 0..r { if q[i]==c||(q[i]-c).abs()==(r-i) as i64 {return false;} } true }
fn put(q:&mut Vec<i64>,r:usize,n:usize)->i64{ if r==n {return 1;} let mut t=0; for c in 0..n as i64 { if ok(q,r,c) { q[r]=c; t+=put(q,r+1,n); } } t }
fn main(){ println!("{}",put(&mut vec![0;10],0,10)); }
