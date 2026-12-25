struct N x y l r
s=1
new(x)=
 global s
 s=s*48271%2147483647
 N(x,s,nil,nil)
merge(a,b)=
 if not a: return b
 if not b: return a
 if a.y<b.y:
  a.r=merge(a.r,b)
  return a
 b.l=merge(a,b.l)
 b
cut(o,v)=
 if not o: return nil,nil
 if o.x<v:
  a,b=cut(o.r,v)
  o.r=a
  return o,b
 a,b=cut(o.l,v)
 o.l=b
 a,o
split(o,v)=
 a,q=cut(o,v)
 b,c=cut(q,v+1)
 a,b,c
t=nil
c=5
n=0
for i in 1..1000000:
 c=(c*57+43)%10007
 a,b,d=split(t,c)
 if i%3==0:
  if not b: b=new c
 elif i%3==1: b=nil
 elif b: n+=1
 t=merge(merge(a,b),d)
n
