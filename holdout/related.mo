use json
P=json(read args[0]).a
T=[p in P: [t in p.at("tags").a: t.s]]
m={}
for i,t in T: for x in t: m[x].push(i)
n=len P
c=u8[n]
r=[]
for i,t in T:
 for x in t: for j in m[x]: c[j]+=1
 c[i]=0
 a=[0]*5
 b=[0]*5
 l=0
 for q in 0..n by 64:
  z=min(n,q+64)
  if max(j in q..z: c[j])<=l: continue
  for j in q..z:
   v=c[j]
   if v>l:
    k=4
    while k>0 and a[k-1]<v:
     a[k]=a[k-1]
     b[k]=b[k-1]
     k-=1
    a[k]=v
    b[k]=j
    l=a[4]
 for j<n: c[j]=0
 r+="{{\"_id\":{str P[i].at("_id")},\"tags\":{str P[i].at("tags")},\"related\":[{[j in b: str P[j]].join(",")}]}}"
write(args[1],"[{r.join(",")}]")
