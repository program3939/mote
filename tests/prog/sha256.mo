primes(n)=
 r=[]
 x=2
 while len r<n:
  if all(p in r: x%p!=0): r+=x
  x+=1
 r
frac(x)=int((x-floor x)*2.**32)
ror(x,n)=(x>>n|x<<32-n)&0xffffffff
P=primes 64
K=[p in P: frac(p**(1./3))]
sha(s)=
 h=[i<8: frac sqrt P[i]]
 m=[c in s: c]+[128]
 while len m%64!=56: m+=0
 n=len s*8
 for i<8: m+=n>>56-8*i&255
 for b in 0..len m by 64:
  w=[i<16: m[b+4*i]<<24|m[b+4*i+1]<<16|m[b+4*i+2]<<8|m[b+4*i+3]]
  for i in 16..64:
   x=w[i-15]
   y=w[i-2]
   w+=(w[i-16]+(ror(x,7)^ror(x,18)^x>>3)+w[i-7]+(ror(y,17)^ror(y,19)^y>>10))&0xffffffff
  a,b2,c,d,e,f,g,q=h[0],h[1],h[2],h[3],h[4],h[5],h[6],h[7]
  for i<64:
   t=q+(ror(e,6)^ror(e,11)^ror(e,25))+(e&f^~e&g)+K[i]+w[i]
   u=(ror(a,2)^ror(a,13)^ror(a,22))+(a&b2^a&c^b2&c)
   q=g
   g=f
   f=e
   e=(d+t)&0xffffffff
   d=c
   c=b2
   b2=a
   a=(t+u)&0xffffffff
  for i,v in [a,b2,c,d,e,f,g,q]: h[i]=(h[i]+v)&0xffffffff
 [x in h: "{x:08x}"].join("")
sha ""
sha "abc"
sha("a"*1000)
