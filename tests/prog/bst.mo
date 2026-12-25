struct N k l r
ins(t,k)=
 if t==nil: return N(k,nil,nil)
 if k<t.k: t.l=ins(t.l,k)
 elif k>t.k: t.r=ins(t.r,k)
 t
rem(t,k)=
 if not t: return nil
 if k<t.k: t.l=rem(t.l,k)
 elif k>t.k: t.r=rem(t.r,k)
 elif not t.l: return t.r
 elif not t.r: return t.l
 else:
  m=t.r
  while m.l: m=m.l
  t.k=m.k
  t.r=rem(t.r,m.k)
 t
depth(t)=t?1+max(depth t.l,depth t.r):0
inorder(t,o)=
 if t:
  inorder(t.l,o)
  o+=t.k
  inorder(t.r,o)
t=nil
x=1
for i<3000:
 x=x*16807%2147483647
 if x%3: t=ins(t,x%500)
 else: t=rem(t,x%500)
o=[]
inorder(t,o)
len o,sum o,depth t
o[:12]
