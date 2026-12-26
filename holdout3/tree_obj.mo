use la
struct T l r v
new(v,d)=
 t=T(nil,nil,v)
 if d>0:
  t.l=new(v-(1<<d-1),d-1)
  t.r=new(v+(1<<d-1),d-1)
 t
total(t)=
 s=t.v+1
 if t.l: s+=total t.l
 if t.r: s+=total t.r
 s
res=0
run()=
 global res
 res=wrap(res+total new(0,20))
for i<6: run()
t=time
for i<30: run()
"{res} {time-t:.4}"
