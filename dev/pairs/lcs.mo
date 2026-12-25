x=1
r()=
 global x
 x=(x*1103515245+12345)%2**31
 x//65536
a=[i<5000: r()%20]
b=[i<5000: r()%20]
p=[0]*(len b+1)
for i<len a:
 q=[0]*(len b+1)
 for j<len b:
  if a[i]==b[j]: q[j+1]=p[j]+1
  else: q[j+1]=max(q[j],p[j+1])
 p=q
p[-1]
