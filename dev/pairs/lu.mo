n=500
x=3
a=[]
for i<n:
 r=[]
 for j<n:
  x=(x*1103515245+12345)%2**31
  r+=x/2**31+(i==j)*n
 a+=[r]
for k<n:
 for i in k+1..n:
  f=a[i][k]/a[k][k]
  a[i][k]=f
  for j in k+1..n: a[i][j]-=f*a[k][j]
"{sum(i<n: a[i][i]):.6}"
