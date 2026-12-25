fn f(mut n:i64)->i64{ let mut c=0; let mut d=2; while d*d<=n { while n%d==0 {n/=d;c+=1;} d+=1; } c+(n>1) as i64 }
fn main(){ println!("{}",(1000000..1100000).map(f).sum::<i64>()); }
