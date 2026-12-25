ms(a)=
 if len a<2: return a
 m=len a//2
 l=ms a[:m]
 r=ms a[m:]
 o=[]
 i=j=0
 while i<len l and j<len r:
  if l[i]<=r[j]:
   o+=l[i]
   i+=1
  else:
   o+=r[j]
   j+=1
 o+=l[i:]
 o+=r[j:]
 o
x=1
a=[]
for i<500000:
 x=(x*1103515245+12345)%2**31
 a+=x
b=ms a
all(i<len b-1: b[i]<=b[i+1]),b[0],b[-1]
