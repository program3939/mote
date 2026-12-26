use la
d=u8[100000]
for i<len d: d[i]="ABRACADABRA"[i%11]
bwt(a)=
 n=len a
 s=[0]*n
 c=[0]*256
 for b in a: c[b]+=1
 p=[0]*256
 t=0
 for i<256:
  p[i]=t
  t+=c[i]
 q=[0]*256
 for i<n:
  b=a[i]
  s[p[b]+q[b]]=i
  q[b]+=1
 if n>1:
  r=[0]*n
  k=0
  v=a[s[0]]
  for i in s:
   if a[i]!=v:
    k+=1
    v=a[i]
   r[i]=k
  k=1
  while k<n:
   w=[i<n: (r[i],r[(i+k)%n])]
   s=sort i in s: w[i]
   z=[0]*n
   for i in 1..n: z[s[i]]=z[s[i-1]]+(w[s[i-1]]!=w[s[i]])
   r=z
   k*=2
 o=u8[n]
 j=0
 for i,x in s:
  if x==0:
   o[i]=a[n-1]
   j=i
  else: o[i]=a[x-1]
 o,j
res=0
run()=
 global res
 o,j=bwt d
 res=wrap(res+len o)
for i<6: run()
t=time
for i<30: run()
"{res} {time-t:.4}"
