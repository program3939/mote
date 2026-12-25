g(n,s)=[i<n j<n: s/n/n*(i-j)*(i+j)]
calc(n)=
 n=n//2*2
 a=g(n,1.)
 b=g(n,2.)
 c=[i<n j<n: sum k<n: a[i,k]*b[k,j]]
 c[n//2,n//2]
if abs(calc 101+18.67)>.1: exit 1
calc arg
