n=arg
A(i,j)=(i+j)*(i+j+1)//2+i+1
f(v)=
 u=[i<n: sum j<n: v[j]/A(i,j)]
 [i<n: sum j<n: u[j]/A(j,i)]
u=[i<n: 1.0]
for t<10:
 v=f(u)
 u=f(v)
"{sqrt(sum(i: u[i]*v[i])/sum(i: v[i]**2)):.9}"
