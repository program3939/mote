w=61
h=41
s=5
g=[y<h: [x<w: 0]]
for y<h:
 for x<w:
  s=(s*1103515245+12345)%2**31
  g[y][x]=s//1000%10<3
g[0][0]=0
q=[(0,0)]
d={}
d[0,0]=1
i=0
while i<len q:
 x,y=q[i]
 i+=1
 for a,b in [(1,0),(0,1),(-1,0),(0,-1)]:
  u=x+a
  v=y+b
  if u<0 or v<0 or u>=w or v>=h: continue
  if g[v][u] or d[u,v]: continue
  d[u,v]=d[x,y]+1
  q.push((u,v))
len q,max(k,v in d: v)
z=0
for y<h:
 r=""
 for x<w: r+=g[y][x]?"#":d[x,y]?str(d[x,y]%10):"."
 if y%10==0: r
