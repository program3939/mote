go(a,k)=
 if k==len a: return a[0]<a[-1] and a[3]>a[4]
 n=0
 for i in k..len a:
  swap(a,k,i)
  n+=go(a,k+1)
  swap(a,k,i)
 n
go([i<10: i],0)
