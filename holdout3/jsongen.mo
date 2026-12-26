use la
struct P x y z name opts
r8(v)=floor(v*100000000+.5)/100000000
a=[]
for i<20000:
 x=r8 rndf 1.
 y=r8 rndf 1.
 z=r8 rndf 1.
 u=rndf 1.
 n="{u:.7} {rnd 10000}"
 m={}
 m["1"]=(1,1)
 a.push(P(x,y,z,n,m))
opts(m)=[k,v in m: "{k:q}:[{v[0]},{v[1]?"true":"false"}]"].join(",")
gen()="{{\"coordinates\":["+[p in a: "{{\"x\":{p.x},\"y\":{p.y},\"z\":{p.z},\"name\":{p.name:q},\"opts\":{{{opts p.opts}}}}}"].join(",")+"],\"info\":\"some info\"}}"
res=0
s=""
run()=
 global res,s
 s=gen()
 if s.starts("{{\"coordinates\":"): res+=1
for i<20: run()
t=time
for i<100: run()
t=time-t
"{res} {t:.4} {len s} {cs s}"
