struct E d v
less(a,b)=a.d<b.d or a.d==b.d and a.v<b.v
up(h,x)=
 h.push(x)
 i=len h-1
 while i>0 and less(h[i],h[(i-1)//2]):
  swap(h,i,(i-1)//2)
  i=(i-1)//2
down(h)=
 r=h[0]
 x=pop h
 if len h:
  h[0]=x
  i=0
  while 1:
   c=2*i+1
   if c>=len h: break
   if c+1<len h and less(h[c+1],h[c]): c+=1
   if not less(h[c],h[i]): break
   swap(h,i,c)
   i=c
 r
n=2000
g=[i<n: []]
x=7
for i<n*5:
 x=(x*1103515245+12345)%2147483648
 a=x%n
 x=(x*1103515245+12345)%2147483648
 b=x%n
 g[a].push(E(1+x//n%100,b))
dist=[inf]*n
dist[0]=0.
h=[]
up(h,E(0,0))
while len h:
 e=down h
 if e.d>dist[e.v]: continue
 for q in g[e.v]:
  if e.d+q.d<dist[q.v]:
   dist[q.v]=e.d+q.d
   up(h,E(e.d+q.d,q.v))
count(i<n: dist[i]<inf),sum(i<n,dist[i]<inf: dist[i]),max(i<n,dist[i]<inf: dist[i])
