n=2000000
x=1
a=[]
for i<n:
 x=(x*1103515245+12345)%2**31
 a+=x//65536%2001-1000
p=[0]
for v in a: p+=p[-1]+v
best=-10**9
lo=0
for i in 1..=n:
 best=max(best,p[i]-lo)
 lo=min(lo,p[i])
k=1000
m=max(i<=n-k: p[i+k]-p[i])
h=[0]*2001
for v in a: h[v+1000]+=1
best,m,argmax h,max h,count(i<n-1: a[i]<0 and a[i+1]>=0)
