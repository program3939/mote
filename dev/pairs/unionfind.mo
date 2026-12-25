find(p,x)=
 while p[x]!=x:
  p[x]=p[p[x]]
  x=p[x]
 x
n=1000000
p=[i<n: i]
z=[1]*n
x=1
c=n
for i<n*2:
 x=(x*1103515245+12345)%2**31
 a=find(p,x//8%n)
 x=(x*1103515245+12345)%2**31
 b=find(p,x//8%n)
 if a!=b:
  if z[a]<z[b]: a,b=b,a
  p[b]=a
  z[a]+=z[b]
  c-=1
c,max z
