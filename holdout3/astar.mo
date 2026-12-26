use la
V=500000
M=2147483647
adj=[i<V: []]
edge(u,v)=
 adj[u].push(v)
 adj[v].push(u)
for i in 1..V: edge(i,i-1)
for v<V:
 for q<rnd 20:
  u=v+rnd 1000-500
  if u>=0 and u<V and u!=v: edge(v,u)
struct H f v
less(a,b)=a.f<b.f or a.f==b.f and a.v<b.v
up(h,x)=
 h.push(x)
 i=len h-1
 while i>0 and less(h[i],h[(i-1)//2]):
  swap(h,i,(i-1)//2)
  i=(i-1)//2
down(h)=
 swap(h,0,len h-1)
 r=pop h
 i=0
 while 1:
  c=2*i+1
  if c>=len h: break
  if c+1<len h and less(h[c+1],h[c]): c+=1
  if not less(h[c],h[i]): break
  swap(h,i,c)
  i=c
 r
path(s,e)=
 if s==e: return 0
 g=i32[V]
 b=i32[V]
 for i<V:
  g[i]=M
  b[i]=M
 g[s]=0
 b[s]=e-s
 h=[]
 up(h,H(e-s,s))
 while len h:
  c=down h
  if c.v==e: return g[c.v]
  for n in adj[c.v]:
   t=g[c.v]+1
   if t<g[n]:
    g[n]=t
    f=t+e-n
    if f<b[n]:
     b[n]=f
     up(h,H(f,n))
 -1
res=0
for i<200: res=wrap(res+path(0,V-1))
t=time
for i<1000: res=wrap(res+path(0,V-1))
"{res} {time-t:.4}"
