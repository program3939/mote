s,n=ints
m=s*10
W=[i<m: 0]
N=[i<=s: 0]
P=[i<=s: 0]
K=[i<=s: 0]
x=u=h=0
y=1
for t<n:
 x=(x*1103515245+12345)%2**31
 k=x%m
 e=W[k]
 if e:
  N[P[e]]=N[e]
  P[N[e]]=P[e]
 else:
  if u<s:
   u+=1
   e=u
  else:
   e=N[0]
   W[K[e]]=0
   N[0]=N[e]
   P[N[e]]=0
  K[e]=k
  W[k]=e
 N[P[0]]=e
 P[e]=P[0]
 N[e]=0
 P[0]=e
 y=(y*1103515245+12345)%2**31
 e=W[y%m]
 if e:
  h+=1
  N[P[e]]=N[e]
  P[N[e]]=P[e]
  N[P[0]]=e
  P[e]=P[0]
  N[e]=0
  P[0]=e
h
n-h
