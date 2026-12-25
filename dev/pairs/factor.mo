f(n)=
 c=0
 d=2
 while d*d<=n:
  while n%d==0:
   n//=d
   c+=1
  d+=1
 c+(n>1)
sum i in 1000000..1100000: f i
