use la
struct Cell k n x y
W=1400
H=1400
g=[y<H: [x<W: Cell(0,[(0,0)]*4,x,y)]]
for y<H: for x<W:
 if x==0 or y==0 or x==W-1 or y==H-1: g[y][x].k=4
 else:
  n=[(y-1,x),(y+1,x),(y,x+1),(y,x-1)]
  for q<4:
   i=rnd 4
   j=rnd 4
   if i!=j: swap(n,i,j)
  g[y][x].n=n
g[1][1].k=2
g[H-2][W-2].k=3
ok(k)=k>=1 and k<=3
dig(a,b)=
 s=[(a,b)]
 while len s:
  y,x=pop s
  c=g[y][x]
  m=sum p,q in c.n: ok(g[p][q].k)
  if m==1:
   c.k=1
   for p,q in c.n: if g[p][q].k==0: s.push((p,q))
open(y,x)=
 c=g[y][x]
 c.k=1
 w=[]
 for p,q in c.n: if g[p][q].k==0: w.push((p,q))
 m=sum p,q in c.n: ok(g[p][q].k)
 if m>1: return
 for p,q in w: open(p,q)
for y,x in g[1][1].n: if g[y][x].k==0: dig(y,x)
for y,x in g[H-2][W-2].n: if g[y][x].k==0: open(y,x)
struct Q y x p
bfs()=
 e=[y<H: u8[W]]
 a=[Q(1,1,-1)]
 q=[0]
 e[1][1]=1
 h=0
 while h<len q:
  i=q[h]
  h+=1
  for y,x in g[a[i].y][a[i].x].n:
   if y==H-2 and x==W-2:
    r=[(y,x)]
    c=i
    while c>=0:
     r.push((a[c].y,a[c].x))
     c=a[c].p
    return rev r
   if ok g[y][x].k and not e[y][x]:
    e[y][x]=1
    a.push(Q(y,x,i))
    q.push(len a-1)
 []
res=0
r=[(0,0)]
run()=
 global res,r
 r=bfs()
 res=wrap(res+len r)
for i<14: run()
t=time
for i<70: run()
t=time-t
y,x=r[len r//2]
"{wrap(res+(len r?x*y:0))} {t:.4}"
