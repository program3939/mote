g={}
for x,y in [(1,0),(2,1),(0,2),(1,2),(2,2),(10,10),(11,10),(12,10)]: g[x,y]=1
for t<40:
 n={}
 for k,v in g:
  x,y=k
  for a in -1..2,b in -1..2: if a or b: n[x+a,y+b]+=1
 h={}
 for k,c in n: if c==3 or c==2 and k in g: h[k]=1
 g=h
len g
for x,y in sort p in keys g: p: put "{x},{y} "
""
