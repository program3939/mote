#[derive(Clone,Copy)] struct S{d:i64,v:usize}
fn push2(h:&mut Vec<S>,x:S){ h.push(x); let mut i=h.len()-1; while i>0 && h[i].d<h[(i-1)/2].d { h.swap(i,(i-1)/2); i=(i-1)/2; } }
fn pop2(h:&mut Vec<S>)->S{ let l=h.len()-1; h.swap(0,l); let r=h.pop().unwrap(); let mut i=0; loop { let mut c=2*i+1; if c>=h.len(){break;} if c+1<h.len() && h[c+1].d<h[c].d {c+=1;} if !(h[c].d<h[i].d){break;} h.swap(i,c); i=c; } r }
fn main(){ let n=600usize; let mut x:i64=7; let mut w=vec![vec![0i64;n];n]; for i in 0..n { for j in 0..n { x=(x*1103515245+12345)%(1<<31); w[i][j]=x/65536%9+1; } } let mut d=vec![1_000_000_000i64;n*n]; d[0]=0; let mut h=vec![]; push2(&mut h,S{d:0,v:0});
 while !h.is_empty() { let e=pop2(&mut h); if e.d>d[e.v]{continue;} let (r,c)=((e.v/n) as i64,(e.v%n) as i64); for (a,b) in [(1i64,0i64),(0,1),(-1,0),(0,-1)] { let y=r+a; let z=c+b; if y<0||z<0||y>=n as i64||z>=n as i64 {continue;} let g=e.d+w[y as usize][z as usize]; let k=y as usize*n+z as usize; if g<d[k] { d[k]=g; push2(&mut h,S{d:g,v:k}); } } }
 println!("{} {}",d[n*n-1],d.iter().sum::<i64>()); }
