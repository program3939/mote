deps={}
names={}
for l in lines:
 if ":" not in l: continue
 a,b=l.split(":")
 names[a]=1
 for d in b.split():
  deps[a].push(d)
  names[d]=1
state={}
order=[]
visit(n)=
 if state[n]==2: return
 if state[n]==1:
  "cycle at {n}"
  exit 3
 state[n]=1
 for d in sort x in deps[n]: x: visit d
 state[n]=2
 order.push(n)
for n in sort keys names: visit n
order.join(" ")
"{len order} targets"
