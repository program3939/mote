struct N v n
h=nil
for i<200000: h=N(i,h)
t=0
for q<50:
 p=nil
 while h:
  k=h.n
  h.n=p
  p=h
  h=k
 h=p
 e=h
 while e:
  t+=e.v*(q+1)%7
  e=e.n
t
