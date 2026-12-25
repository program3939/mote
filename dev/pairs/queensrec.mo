ok(q,r,c)=
 for i<r: if q[i]==c or abs(q[i]-c)==r-i: return 0
 1
put2(q,r,n)=
 if r==n: return 1
 t=0
 for c<n:
  if ok(q,r,c):
   q[r]=c
   t+=put2(q,r+1,n)
 t
put2([0]*10,0,10)
