# arbitrary precision integers: Big_int(5), big("123"), + - * // % ** and comparisons, printing
# magnitude: base 10^9, least significant limb first, no leading zeros
struct Big neg d
Big_int(x)=
 r=[]
 n=x<0
 x=abs x
 while x:
  r+=x%1000000000
  x//=1000000000
 Big(n,r)
big(s)=
 s=str s
 n=s.starts("-")
 r=[]
 i=len s
 while i>n:
  r+=int s[max(n,i-9):i]
  i-=9
 bigfix(n,r)
bigfix(n,r)=
 while r and r[-1]==0: pop r
 Big(len r?n:0,r)
magcmp(a,b)=
 if len a!=len b: return len a<len b?-1:1
 for i in len a-1..-1 by -1: if a[i]!=b[i]: return a[i]<b[i]?-1:1
 0
magadd(a,b)=
 if len a<len b: return magadd(b,a)
 r=[i<len a: 0+1000000000]
 c=0
 for i<len b:
  x=a[i]+b[i]+c
  c=x>=1000000000
  r[i]=c?x-1000000000:x
 for i in len b..len a:
  x=a[i]+c
  c=x>=1000000000
  r[i]=c?x-1000000000:x
 if c: r+=1
 r
magsub(a,b)=
 r=[i<len a: 0+1000000000]
 c=0
 for i<len b:
  x=a[i]-b[i]-c
  c=x<0
  r[i]=c?x+1000000000:x
 for i in len b..len a:
  x=a[i]-c
  c=x<0
  r[i]=c?x+1000000000:x
 while r and r[-1]==0: pop r
 r
magmuls(a,m)=
 r=[i<len a: 0+1000000000]
 c=0
 for i<len a:
  x=a[i]*m+c
  c=x//1000000000
  r[i]=x-c*1000000000
 if c: r+=c
 r
magmul(a,b)=
 if len a<len b: return magmul(b,a)
 if len b==0: return b
 if len b==1: return magmuls(a,b[0])
 if len b>=40:
  h=(len a+1)//2
  if len b<=h:
   x=magmul(a[:h],b)
   y=magmul(a[h:],b)
   return magadd(x,magshift(y,h))
  p=magmul(a[h:],b[h:])
  q=magmul(magfix(a[:h]),magfix(b[:h]))
  s=magsub(magsub(magmul(magadd(magfix(a[:h]),a[h:]),magadd(magfix(b[:h]),b[h:])),p),q)
  return magadd(magadd(q,magshift(s,h)),magshift(p,2*h))
 r=[i<len a+len b: 1000000000-1000000000]
 for i<len b:
  c=0
  y=b[i]
  for j<len a:
   x=a[j]*y+r[i+j]+c
   c=x//1000000000
   r[i+j]=x-c*1000000000
  r[i+len a]=c
 while r and r[-1]==0: pop r
 r
magfix(a)=
 while a and a[-1]==0: pop a
 a
magshift(a,n)=len a?[i<n: 0]+a:a
magdivs(a,m)=
 q=[i<len a: 0+1000000000]
 r=0
 for i in len a-1..-1 by -1:
  r=r*1000000000+a[i]
  q[i]=r//m
  r-=q[i]*m
 while q and q[-1]==0: pop q
 q,r
# quotient and remainder of magnitudes (Knuth D)
magdiv(a,b)=
 if len b==0: exit(1//len b)
 if magcmp(a,b)<0: return [0][1:],a
 if len b==1:
  q,r=magdivs(a,b[0])
  return q,(r?[r]:[0][1:])
 if len b>60: return magdivnewton(a,b)
 f=1000000000//(b[-1]+1)
 u=magmuls(a,f)
 v=magmuls(b,f)
 n=len v
 while len u<=len a: u+=0
 q=[i<len u-n: 0+1000000000]
 t=v[-1]
 s=v[-2]
 for j in len u-n-1..-1 by -1:
  x=u[j+n]*1000000000+u[j+n-1]
  g=x//t
  r=x-g*t
  while g>=1000000000 or r<1000000000 and g*s>r*1000000000+u[j+n-2]:
   g-=1
   r+=t
  c=0
  for i<n:
   y=g*v[i]+c
   c=y//1000000000
   z=u[j+i]-(y-c*1000000000)
   if z<0:
    z+=1000000000
    c+=1
   u[j+i]=z
  z=u[j+n]-c
  if z<0:
   g-=1
   c=0
   for i<n:
    y=u[j+i]+v[i]+c
    c=y>=1000000000
    u[j+i]=c?y-1000000000:y
   z+=c
  u[j+n]=max(z,0)
  q[j]=g
 w,z=magdivs(magfix(u),f)
 magfix(q),w
# large divisors: multiply with a reciprocal computed by Newton iteration
magdivnewton(a,b)=
 n=len b
 k=len a-n+1
 if k<n:
  h=n-k-1
  if h>0:
   q,r=magdiv(a[h:],b[h:])
   p=magmul(q,b)
   while magcmp(p,a)>0:
    q=magsub(q,[1])
    p=magsub(p,b)
   r=magsub(a,p)
   while magcmp(r,b)>=0:
    q=magadd(q,[1])
    r=magsub(r,b)
   return q,r
 e=maginv(b,max(k,n)+1)
 q=magmul(a,e)
 q=q[n+max(k,n)+1:]
 p=magmul(q,b)
 while magcmp(p,a)>0:
  q=magsub(q,[1])
  p=magsub(p,b)
 r=magsub(a,p)
 while magcmp(r,b)>=0:
  q=magadd(q,[1])
  r=magsub(r,b)
 q,r
# floor-ish of B^(len b+k)/b, short by a few units at most
maginv(b,k)=
 n=len b
 if k<=50 and n<=50:
  q,r=magdiv(magshift([1],n+k),b)
  return q
 if k<=50:
  h=n-k-2
  if h>0: return maginv(magadd(b[h:],[1]),k)
  q,r=magdivslow(magshift([1],n+k),b)
  return q
 h=k//2+1
 c=n>k+2?b[n-k-2:]:b
 x=maginv(c,h)
 m=len c
 y=magmul(magmul(x,x),c)[m+2*h-k:]
 z=magshift(magmuls(x,2),k-h)
 r=magcmp(z,y)>0?magsub(z,y):z
 r=magcmp(r,[2])>0?magsub(r,[2]):r
 r
magdivslow(a,b)=
 q,r=[0][1:],[0][1:]
 for i in len a-1..-1 by -1:
  r=magfix([a[i]]+r)
  lo=0
  hi=1000000000
  while hi-lo>1:
   m=(lo+hi)//2
   if magcmp(magmuls(b,m),r)<=0: lo=m
   else: hi=m
  if lo: r=magsub(r,magmuls(b,lo))
  q+=lo
 magfix(rev q),r
Big_cmp(a,b)=
 if a.neg!=b.neg: return a.neg?-1:1
 c=magcmp(a.d,b.d)
 a.neg?-c:c
Big_add(a,b)=
 if a.neg==b.neg: return Big(a.neg,magadd(a.d,b.d))
 c=magcmp(a.d,b.d)
 if c==0: return Big(0,[0][1:])
 c>0?Big(a.neg,magsub(a.d,b.d)):Big(b.neg,magsub(b.d,a.d))
Big_sub(a,b)=Big_add(a,Big(len b.d?1-b.neg:0,b.d))
Big_mul(a,b)=len a.d and len b.d?Big(a.neg!=b.neg,magmul(a.d,b.d)):Big(0,[0][1:])
Big_div(a,b)=
 q,r=magdiv(a.d,b.d)
 if a.neg!=b.neg and len r: q=magadd(q,[1])
 bigfix(a.neg!=b.neg,q)
Big_mod(a,b)=
 q,r=magdiv(a.d,b.d)
 if len r and a.neg!=b.neg: r=magsub(b.d,r)
 bigfix(b.neg,r)
Big_pow(a,n)=
 r=Big_int(1)
 while n:
  if n&1: r=Big_mul(r,a)
  n>>=1
  if n: a=Big_mul(a,a)
 r
Big_str(a)=
 if len a.d==0: return "0"
 s=a.neg?"-":""
 s+=str a.d[-1]
 for i in len a.d-2..-1 by -1: s+="{a.d[i]:09}"
 s
