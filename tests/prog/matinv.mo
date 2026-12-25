inv(a)=
 n=len a
 m=[i<n: a[i]+[j<n: float(i==j)]]
 for c<n:
  p=argmax i in c..n: abs m[i][c]
  swap(m,c,p)
  d=m[c][c]
  for j<2*n: m[c][j]/=d
  for i<n:
   if i==c: continue
   f=m[i][c]
   for j<2*n: m[i][j]-=f*m[c][j]
 [i<n: m[i][n:]]
n=30
a=[i<n: [j<n: 1./(1+abs(i-j))+(i==j)]]
b=inv a
e=max i<n,j<n: abs(sum(k<n: a[i][k]*b[k][j])-(i==j))
e<1e-9
"{b[0][0]:.6} {b[3][7]:.6}"
