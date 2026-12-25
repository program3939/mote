struct C r i
fft(a)=
 n=len a
 if n==1: return a
 e=fft [k<n//2: a[2*k]]
 o=fft [k<n//2: a[2*k+1]]
 r=e+o
 for k<n//2:
  w=-2*pi*k/n
  c=cos w
  s=sin w
  x=c*o[k].r-s*o[k].i
  y=c*o[k].i+s*o[k].r
  r[k]=C(e[k].r+x,e[k].i+y)
  r[k+n//2]=C(e[k].r-x,e[k].i-y)
 r
a=[k<2**17: C(float(k*7919%1000)/1000,0.)]
b=fft a
"{sum(x in b: x.r*x.r+x.i*x.i)/len b:.6} {b[5].r:.6} {b[77].i:.6}"
