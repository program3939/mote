struct P name age score
x=5
r()=
 global x
 x=(x*1103515245+12345)%2**31
 x//1024
a=[i<300000: P("user{r()%100000}",18+r()%60,(r()%1000)/10)]
a=sort p in a: (p.age,p.name)
a[0].name,a[-1].name
g={}
for p in a: g[p.age].push(p)
t=0
for k in sort keys g:
 q=g[k]
 t+=max(p in q: p.score)*len q
t
c={}
for p in a: c[p.name]+=p.score
b=sort k in c: (-c[k],k)
for k in b[:3]: "{k} {c[k]:.1}"
