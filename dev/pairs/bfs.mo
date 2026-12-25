n=300000
x=1
g=[i<n: []]
for i<n*4:
 x=(x*1103515245+12345)%2**31
 a=x//8%n
 x=(x*1103515245+12345)%2**31
 b=x//8%n
 g[a]+=b
 g[b]+=a
t=0
for s<5:
 d=[-1]*n
 d[s]=0
 q=[s]
 i=0
 while i<len q:
  u=q[i]
  i+=1
  for v in g[u]:
   if d[v]<0:
    d[v]=d[u]+1
    q+=v
 t+=sum d
t
