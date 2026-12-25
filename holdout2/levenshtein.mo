lev(a,b)=
 d=[i<=len a,j<=len b: i*j?min(d[i-1,j]+1,d[i,j-1]+1,d[i-1,j-1]+(a[i-1]!=b[j-1])):i+j]
 d[-1,-1]
r=[i,a in args,j,b in args,i!=j: lev(a,b)]
"times: {len r}"
"min_distance: {min r}"
