n=arg
p=[i<n: i]
q=[i<n: i]
c=[i<=n: 0]
s=m=t=i=0
while i<n:
 f=0
 if p[0]:
  for j<n: q[j]=p[j]
  while q[0]:
   a=0
   b=q[0]
   while a<b:
    x=q[a]
    q[a]=q[b]
    q[b]=x
    a+=1
    b-=1
   f+=1
 m=max(m,f)
 s+=t%2?-f:f
 t+=1
 i=g=1
 while g and i<n:
  x=p[0]
  for j<i: p[j]=p[j+1]
  p[i]=x
  c[i]+=1
  g=c[i]>i
  if g:
   c[i]=0
   i+=1
s
"Pfannkuchen",n,m
