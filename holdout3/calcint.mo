use calc
div2(a,b)=
 if b==0: return 0
 if a>=0 and b>0 or a<0 and b<0: return a//b
 -(abs a//abs b)
eval(t,m)=
 k=t.k
 if k=='n': return t.n
 if k=='v': return m[t.s]
 if k=='=':
  v=eval(t.l,m)
  m[t.s]=v
  return v
 a=eval(t.l,m)
 b=eval(t.r,m)
 if k=='+': return a+b
 if k=='-': return a-b
 if k=='*': return a*b
 if k=='/': return div2(a,b)
 if b==0: return 0
 a-div2(a,b)*b
ast=parse program 35000
res=0
run()=
 global res
 m={}
 r=0
 for e in ast: r=eval(e,m)
 res=wrap(res+r)
for i<20: run()
t=time
for i<100: run()
"{res} {time-t:.4}"
