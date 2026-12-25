struct T c n
new()=T([nil]*26,0)
x=1
r()=
 global x
 x=(x*1103515245+12345)%2**31
 x//65536
root=new()
for i<200000:
 t=root
 for j<3+r()%5:
  c=r()%26
  if not t.c[c]: t.c[c]=new()
  t=t.c[c]
 t.n+=1
cnt(t)=1+sum(k in t.c,k: cnt k)
top(t)=max(t.n,(any(k in t.c: k!=nil)?max(k in t.c,k: top k):0))
cnt root,top root
