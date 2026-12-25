struct S d v
less(a,b)=a.d<b.d
push2(h,x)=
 h+=x
 i=len h-1
 while i>0 and less(h[i],h[(i-1)//2]):
  swap(h,i,(i-1)//2)
  i=(i-1)//2
pop2(h)=
 swap(h,0,len h-1)
 r=pop h
 i=0
 while 1:
  c=2*i+1
  if c>=len h: break
  if c+1<len h and less(h[c+1],h[c]): c+=1
  if not less(h[c],h[i]): break
  swap(h,i,c)
  i=c
 r
n=600
x=7
w=[i<n: [j<n: 0]]
for i<n: for j<n:
 x=(x*1103515245+12345)%2**31
 w[i][j]=x//65536%9+1
d=[i<n*n: 10**9]
d[0]=0
h=[]
push2(h,S(0,0))
while len h:
 e=pop2 h
 if e.d>d[e.v]: continue
 r,c=e.v//n,e.v%n
 for a,b in [(1,0),(0,1),(-1,0),(0,-1)]:
  y=r+a
  z=c+b
  if y<0 or z<0 or y>=n or z>=n: continue
  g=e.d+w[y][z]
  if g<d[y*n+z]:
   d[y*n+z]=g
   push2(h,S(g,y*n+z))
d[-1],sum d
