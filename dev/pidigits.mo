use big
n=arg
k,a,b,d=1,Big_int 4,Big_int 3,Big_int 1
i=0
while i<n:
 u=a//d
 if u==b//d:
  put "{u}"
  i+=1
  if i%10==0: "\t:{i}"
  t=u*10*d
  a=a*10-t
  b=b*10-t
 else:
  a,b=a*(2*k-1)+b*2,a*(k-1)+b*(k+2)
  d*=2*k+1
  k+=1
if n%10: " "*(10-n%10)+"\t:{n}"
