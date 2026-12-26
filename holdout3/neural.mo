use la
struct S w p s d
struct N th pt out err ins outs
struct Net i h o s
newn()=
 t=rndf(1.)*2-1
 N(t,t,0.,0.,[],[])
news(s,d)=
 w=rndf(1.)*2-1
 S(w,w,s,d)
connect(a,b,s)=
 for i,x in a: for j,y in b:
  k=len s
  s.push(news(i,j))
  x.outs.push(k)
  y.ins.push(k)
calc(n,src,syn)=
 a=0.
 for k in n.ins:
  s=syn[k]
  a+=s.w*src[s.s].out
 a-=n.th
 n.out=1/(1+exp(-a))
update(n,rate,src,syn)=
 for k in n.ins:
  s=syn[k]
  o=src[s.s].out
  t=s.w
  s.w+=rate*1.*n.err*o+.3*(s.w-s.p)
  s.p=t
 t=n.th
 n.th+=rate*1.*n.err*-1+.3*(n.th-n.pt)
 n.pt=t
feed(n,a)=
 for i,x in n.i: x.out=a[i]
 for x in n.h: calc(x,n.i,n.s)
 for x in n.o: calc(x,n.h,n.s)
train(n,a,b)=
 feed(n,a)
 for i,x in n.o:
  x.err=(b[i]-x.out)*x.out*(1-x.out)
  update(x,.3,n.h,n.s)
 for x in n.h:
  t=0.
  for k in x.outs:
   s=n.s[k]
   t+=s.p*n.o[s.d].err
  x.err=t*x.out*(1-x.out)
  update(x,.3,n.i,n.s)
n=Net([i<2: newn()],[i<10: newn()],[i<1: newn()],[])
connect(n.i,n.h,n.s)
connect(n.h,n.o,n.s)
i00=[0.,0.]
i01=[0.,1.]
i10=[1.,0.]
i11=[1.,1.]
t0=[0.]
t1=[1.]
run()=
 for q<1000:
  train(n,i00,t0)
  train(n,i10,t1)
  train(n,i01,t1)
  train(n,i11,t0)
for i<340: run()
reset()
t=time
for i<1700: run()
t=time-t
z=0.
for a in [i00,i01,i10,i11]:
 feed(n,a)
 z+=n.o[0].out
"{cs "{z:.7}"} {t:.4}"
