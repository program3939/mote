struct A id bal hist
x=1
r()=
 global x
 x=(x*1103515245+12345)%2**31
 x//65536
m={}
for i<20000: m["acc{i}"]=A(i,1000,[])
f=0
for i<1000000:
 a=m["acc{r()%20000}"]
 b=m["acc{r()%20000}"]
 v=r()%300
 if a.bal>=v:
  a.bal-=v
  b.bal+=v
  if i%50==0: a.hist.push(v)
 else: f+=1
f,sum(k,a in m: a.bal),max(k,a in m: a.bal),sum(k,a in m: len a.hist)
