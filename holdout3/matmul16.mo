use la
n=900
gen()=[i<n j<n: 1/(n*n)*(i-j)*(i+j)]
a=gen()
b=gen()
res=0
run()=
 global res
 c=[i<n j<n: sum k<n: a[i,k]*b[k,j]]
 res=wrap(res+cs "{c[n>>1,n>>1]:.7}")
for i<2: run()
t=time
for i<10: run()
"{res} {time-t:.4}"
