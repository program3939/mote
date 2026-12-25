struct N{v:i64,n:Option<Box<N>>}
fn main(){ let mut h:Option<Box<N>>=None; for i in 0..200000 { h=Some(Box::new(N{v:i,n:h})); } let mut t=0i64; for q in 0..50 { let mut p=None; while let Some(mut k)=h { h=k.n.take(); k.n=p; p=Some(k); } h=p; let mut e=&h; while let Some(k)=e { t+=k.v*(q+1)%7; e=&k.n; } } println!("{}",t); while let Some(mut k)=h { h=k.n.take(); } }
