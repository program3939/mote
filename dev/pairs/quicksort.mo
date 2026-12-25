qs(a,l,r)=
 while l<r:
  p=a[(l+r)//2]
  i=l
  j=r
  while i<=j:
   while a[i]<p: i+=1
   while a[j]>p: j-=1
   if i<=j:
    swap(a,i,j)
    i+=1
    j-=1
  if j-l<r-i:
   qs(a,l,j)
   l=i
  else:
   qs(a,i,r)
   r=j
x=1
a=[]
for i<3000000:
 x=(x*1103515245+12345)%2**31
 a+=x
qs(a,0,len a-1)
all(i<len a-1: a[i]<=a[i+1]),a[0],a[1500000]
