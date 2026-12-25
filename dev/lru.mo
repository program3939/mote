struct N k v p n
cut(e)=
 e.p.n=e.n
 e.n.p=e.p
add(e)=
 e.p=z.p
 e.n=z
 z.p.n=e
 z.p=e
size,n=int args[0],int args[1]
z=N(0,0,nil,nil)
z.p=z
z.n=z
m={}
x=h=0
y=1
for t<n:
 x=(x*1103515245+12345)%2**31
 k=x%(size*10)
 e=m[k]
 if e:
  e.v=k
  cut e
 elif len m==size:
  e=z.n
  cut e
  del(m,e.k)
  e.k=e.v=k
  m[k]=e
 else:
  e=N(k,k,nil,nil)
  m[k]=e
 add e
 y=(y*1103515245+12345)%2**31
 e=m[y%(size*10)]
 if e:
  h+=1
  cut e
  add e
h
n-h
