n=300
x=5
g=[]
for i<n:
 r=[]
 for j<n:
  x=(x*1103515245+12345)%2**31
  r+=x//65536%4!=0
 g+=[r]
seen=[i<n: [j<n: 0]]
fill(i,j)=
 s=[(i,j)]
 seen[i][j]=1
 c=0
 while len s:
  a,b=pop s
  c+=1
  for y,z in [(a+1,b),(a-1,b),(a,b+1),(a,b-1)]:
   if y>=0 and z>=0 and y<n and z<n and g[y][z] and not seen[y][z]:
    seen[y][z]=1
    s.push((y,z))
 c
t=0
for q<20:
 for i<n: for j<n: seen[i][j]=0
 r=[]
 for i<n: for j<n: if g[i][j] and not seen[i][j]: r+=fill(i,j)
 t+=len r*max r
t
