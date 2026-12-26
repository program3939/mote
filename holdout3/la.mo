last=42
reset()=
 global last
 last=42
rnd(m)=
 global last
 last=(last*3877+29573)%139968
 int(last/139968*m)
rndf(m)=
 global last
 last=(last*3877+29573)%139968
 m*last/139968
cs(s)=
 h=5381
 for c in s: h=h*33+c&0xffffffff
 h
wrap(x)=x&0xffffffff
