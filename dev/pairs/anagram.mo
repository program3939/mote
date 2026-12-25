x=1
r()=
 global x
 x=(x*1103515245+12345)%2**31
 x//65536
w=[i<150000: [j<3+r()%4: chr('a'+r()%8)].join("")]
g={}
for s in w: g[(sort [c in s: chr c]).join("")].push(s)
b=sort k in g: (-len g[k],k)
len g
for k in b[:3]: "{k} {len g[k]}"
