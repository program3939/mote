n=400
x=3
g=[i<n: [j<n: 0]]
for i<n: for j<n:
 x=(x*1103515245+12345)%2**31
 g[i][j]=x//65536%3==0
for t<100:
 h=[i<n: [j<n: 0]]
 for i<n:
  for j<n:
   c=0
   for a in -1..2: for b in -1..2: if a or b: c+=g[(i+a+n)%n][(j+b+n)%n]
   h[i][j]=c==3 or c==2 and g[i][j]
 g=h
sum(r in g: sum r)
