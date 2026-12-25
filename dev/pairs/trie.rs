struct T{c:[Option<Box<T>>;26],n:i64}
fn new()->Box<T>{ Box::new(T{c:Default::default(),n:0}) }
fn cnt(t:&T)->i64{ 1+t.c.iter().flatten().map(|k|cnt(k)).sum::<i64>() }
fn top(t:&T)->i64{ t.n.max(t.c.iter().flatten().map(|k|top(k)).max().unwrap_or(0)) }
fn main(){ let mut x:i64=1; let mut r=||{ x=(x*1103515245+12345)%(1<<31); x/65536 }; let mut root=new(); for _ in 0..200000 { let mut t=&mut root; let n=3+r()%5; for _ in 0..n { let c=(r()%26) as usize; t=t.c[c].get_or_insert_with(new); } t.n+=1; } println!("{} {}",cnt(&root),top(&root)); }
