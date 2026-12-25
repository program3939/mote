solve(n)=
 a=[-1]*n
 l,c,r=[0]*n,[0]*n,[0]*n
 m=k=0
 f=(1<<n)-1
 while 1:
  y=(l[k]|c[k]|r[k])&f
  if (y^f)>>a[k]+1:
   i=a[k]+1
   while i<n and y&1<<i: i+=1
   if k<n-1:
    z=1<<i
    a[k]=i
    k+=1
    l[k]=(l[k-1]|z)<<1
    c[k]=c[k-1]|z
    r[k]=(r[k-1]|z)>>1
    continue
   m+=1
  else: a[k]=-1
  if k==0: return m
  k-=1
solve arg
