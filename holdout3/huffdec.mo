use la
struct H f b leaf l r
struct Code n c
struct Enc d bits f
data(n)=[i<n: "ABRACADABRA"[i%11]]
tree(f)=
 q=[i,x in f,x>0: H(x,i,1)]
 q=sort x in q: x.f
 if len q==1: return H(q[0].f,0,0,q[0],H(0,0,1))
 while len q>1:
  a=pop(q,0)
  b=pop(q,0)
  p=H(a.f+b.f,0,0,a,b)
  l=0
  h=len q
  while l<h:
   m=(l+h)//2
   if q[m].f<p.f: l=m+1
   elif q[m].f>p.f: h=m
   else:
    l=m
    break
  q.insert(l,p)
 pop q
codes(t,c,n,z)=
 if t.leaf:
  if n>0 or t.b: z[t.b]=Code(n,c)
 else:
  codes(t.l,c<<1,n+1,z)
  codes(t.r,c<<1|1,n+1,z)
encode(d)=
 f=[0]*256
 for b in d: f[b]+=1
 z=[i<256: Code(0,0)]
 codes(tree f,0,0,z)
 r=[]
 c=p=t=0
 for b in d:
  k=z[b]
  for i in k.n-1..-1 by -1:
   if k.c>>i&1: c|=1<<7-p
   p+=1
   t+=1
   if p==8:
    r.push(c)
    c=p=0
 if p: r.push(c)
 Enc(r,t,f)
decode(e,root)=
 r=u8[e.bits]
 n=k=i=0
 t=root
 while k<e.bits and i<len e.d:
  b=e.d[i]
  i+=1
  for p in 7..-1 by -1:
   if k>=e.bits: break
   k+=1
   t=b>>p&1?t.r:t.l
   if t.leaf:
    if t.b:
     r[n]=t.b
     n+=1
    t=root
 r.resize(n)
 r
src=data 1000003
e=encode src
res=0
d=u8[0]
run()=
 global res,d
 d=decode(e,tree e.f)
 res=wrap(res+len d)
for i<70: run()
t=time
for i<350: run()
t=time-t
"{res+(len d==len src and all(i<len d: d[i]==src[i])?100000:0)} {t:.4}"
