struct P x y vx vy
s=1
r()=
 global s
 s=(s*1103515245+12345)%2**31
 s/2**31
a=[i<10000: P(r(),r(),r()-.5,r()-.5)]
for t<1000:
 for p in a:
  p.x+=p.vx*.01
  p.y+=p.vy*.01
  if p.x<0 or p.x>1: p.vx=-p.vx
  if p.y<0 or p.y>1: p.vy=-p.vy
"{sum(p in a: p.x+p.y):.6}"
