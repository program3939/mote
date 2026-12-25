struct I s e m
x=11
rnd()=
 global x
 x=x+0x9e3779b9&0xffffffff
 z=(x^x>>16)*0x21f0aaad&0xffffffff
 z=(z^z>>15)*0x735a2d97&0xffffffff
 z^z>>15
gen(n)=
 a=[]
 for i in 1..n:
  s=rnd()&2**28-1
  a+=I(s,s+(rnd()&2**14-1))
 a
index(a)=
 n=len a
 q=l=0
 for i in 0..n by 2:
  q=i
  l=a[i].m=a[i].e
 k=1
 while 1<<k<=n:
  x=1<<k-1
  for i in 2*x-1..n by 4*x: a[i].m=max(a[i].e,a[i-x].m,i+x<n?a[i+x].m:l)
  q+=q>>k&1?-x:x
  if q<n: l=max(l,a[q].m)
  k+=1
 k-1
overlap(a,h,s,e,b)=
 n=len a
 clear b
 t=[((1<<h)-1,h,0)]
 while len t:
  x,k,w=pop t
  if k<=3:
   i=x>>k<<k
   z=min(n,i+(1<<k+1)-1)
   while i<z and a[i].s<e:
    if s<a[i].e: b+=a[i]
    i+=1
  elif w==0:
   y=x-(1<<k-1)
   t+=(x,k,1)
   if y>=n or a[y].m>s: t+=(y,k-1,0)
  elif x<n and a[x].s<e:
   if s<a[x].e: b+=a[x]
   t+=(x+(1<<k-1),k-1,0)
n=1000000
a=gen n
c=gen n
a=sort q in a: q.s
h=index a
b=[]
t=0
for q in c:
 overlap(a,h,q.s,q.e,b)
 if not len b: continue
 s=max(b[0].s,q.s)
 e=min(b[0].e,q.e)
 for i in b:
  u=max(i.s,q.s)
  v=min(i.e,q.e)
  if u>e:
   t+=e-s
   s=u
   e=v
  else: e=max(e,v)
 t+=e-s
t
