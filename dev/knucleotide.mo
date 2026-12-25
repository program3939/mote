g=""
on=0
for l in read(args[0]).split("\n"):
 if on: g+=l
 elif l.starts(">THREE"): on=1
a=[c in g: c>>1&3]
freq(k)=
 m={}
 z=(1<<2*k)-1
 x=0
 for i,c in a:
  x=(x<<2|c)&z
  if i>=k-1: m[x]+=1
 m
name(x,k)=join([i<k: "ACTG"[x>>2*(k-1-i)&3:][:1]],"")
for k in [1,2]:
 m=freq k
 t=sum vals m
 for x in sort(x in m: (-m[x],-x)): "{name(x,k)} {m[x]*100/t:.3}"
 ""
for w in ["GGT","GGTA","GGTATT","GGTATTTTAATT","GGTATTTTAATTTATAGT"]:
 x=0
 for c in w: x=x<<2|c>>1&3
 "{freq(len w)[x]}\t{w}"
