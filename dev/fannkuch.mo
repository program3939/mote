n=arg
p=[i<n: i]
c=[0]*(n+1)
s=m=t=0
while 1:
 f=0
 if p[0]:
  q=copy p
  while q[0]:
   a=0
   b=q[0]
   while a<b:
    swap(q,a,b)
    a+=1
    b-=1
   f+=1
 m=max(m,f)
 s+=t%2?-f:f
 t+=1
 i=1
 while i<n:
  x=p[0]
  for j<i: p[j]=p[j+1]
  p[i]=x
  c[i]+=1
  if c[i]<=i: break
  c[i]=0
  i+=1
 if i==n: break
"{s}\nPfannkuchen({n}) = {m}"
