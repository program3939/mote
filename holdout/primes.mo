struct N c t
sieve(l)=
 p=u8[l+1]
 x=1
 while x*x<l:
  y=1
  while y*y<l:
   n=4*x*x+y*y
   if n<=l and (n%12==1 or n%12==5): p[n]^=1
   n=3*x*x+y*y
   if n<=l and n%12==7: p[n]^=1
   n=3*x*x-y*y
   if x>y and n<=l and n%12==11: p[n]^=1
   y+=1
  x+=1
 r=5
 while r*r<l:
  if p[r]: for i in r*r..l by r*r: p[i]=0
  r+=1
 [2,3]+[i in 5..=l,p[i]: i]
find(l,q)=
 r=N({})
 for e in sieve l:
  h=r
  for c in str e:
   if c not in h.c: h.c[c]=N({})
   h=h.c[c]
  h.t=1
 h=r
 for c in str q: h=h.c[c]
 a=[(h,str q)]
 o=[]
 i=0
 while i<len a:
  h,s=a[i]
  i+=1
  if h.t: o+=int s
  for c,v in h.c: a+=(v,s+chr c)
 sort o
if "{find(100,2)}"!="2 23 29": exit 1
"[{[x in find(5000000,32338): str x].join(", ")}]"
