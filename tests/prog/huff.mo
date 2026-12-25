struct H n c l r
codes(t,pre,out)=
 if t.l==nil: out[t.c]=pre
 else:
  codes(t.l,pre+"0",out)
  codes(t.r,pre+"1",out)
s=input.trim()
f=tally s
q=sort c in keys f: c
q=sort h in [c in q: H(f[c],c,nil,nil)]: (h.n,h.c)
while len q>1:
 a=pop(q,0)
 b=pop(q,0)
 x=H(a.n+b.n,min(a.c,b.c),a,b)
 i=0
 while i<len q and (q[i].n<x.n or q[i].n==x.n and q[i].c<x.c): i+=1
 q.insert(i,x)
out={}
codes(q[0],"",out)
for k in sort keys out: "{chr k} {out[k]}"
e=[c in s: out[c]].join("")
len e
d=""
t=q[0]
for b in e:
 t=b=='0'?t.l:t.r
 if t.l==nil:
  d+=chr t.c
  t=q[0]
d==s
