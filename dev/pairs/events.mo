struct E t k v
up(h,x)=
 h+=x
 i=len h-1
 while i and h[(i-1)//2].t>h[i].t:
  swap(h,i,(i-1)//2)
  i=(i-1)//2
down(h)=
 swap(h,0,len h-1)
 r=pop h
 i=0
 n=len h
 while 2*i+1<n:
  c=2*i+1
  if c+1<n and h[c+1].t<h[c].t: c+=1
  if h[i].t<=h[c].t: break
  swap(h,i,c)
  i=c
 r
x=1
r()=
 global x
 x=(x*1103515245+12345)%2**31
 x//65536
h=[]
for i<1000: up(h,E(r()%1000,i%3,i))
n=[0]*3
s=0
for q<1000000:
 e=down h
 n[e.k]+=1
 s=(s*31+e.v)%1000003
 up(h,E(e.t+1+r()%500,(e.k+e.v)%3,e.v))
n
s,h[0].t
