n=1000
a=[i<n j<n: i*j%7+.5]
b=[i<n j<n: (i+2*j)%5-.25]
c=[i j: sum k: a[i,k]*b[k,j]]
sum c
