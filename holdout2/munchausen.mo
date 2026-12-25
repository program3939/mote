c=[n<10: n?n**n:0]
ok(n)=
 x=n
 t=0
 while x>0:
  t+=c[x%10]
  if t>n: return 0
  x//=10
 t==n
for n<440000000,ok n: n
