use md5
n=(arg+7)//8*8
"P4\n{n} {n}"
w=2/n
b=u8[n*n//8]
for y<n x<n//8:
 b[y*(n//8)+x]=sum k<8:
  r=(x*8+k)*w-1.5
  s=y*w-1
  a=c=i=0
  while i<50 and a*a+c*c<=4:
   a,c=a*a-c*c+r,2*a*c+s
   i+=1
  (i==50 and a*a+c*c<=4)*(128>>k)
md5 bytes b
