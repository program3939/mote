n=400
x=1
d=[i<n: [j<n: 0]]
for i<n: for j<n:
 x=(x*1103515245+12345)%2**31
 d[i][j]=i==j?0:x//65536%1000+1
for k<n: for i<n: for j<n:
 c=d[i][k]+d[k][j]
 if c<d[i][j]: d[i][j]=c
sum(r in d: sum r)
