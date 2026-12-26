use la
struct N v l r
build(a,v,d)=
 i=len a
 a.push(N(v,-1,-1))
 if d>0:
  l=build(a,v-(1<<d-1),d-1)
  r=build(a,v+(1<<d-1),d-1)
  a[i].l=l
  a[i].r=r
 i
total(a,i)=
 n=a[i]
 s=n.v+1
 if n.l>=0: s+=total(a,n.l)
 if n.r>=0: s+=total(a,n.r)
 s
res=0
run()=
 global res
 a=[]
 _=build(a,0,20)
 res=wrap(res+total(a,0))
for i<6: run()
t=time
for i<30: run()
"{res} {time-t:.4}"
