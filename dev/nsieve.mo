n=arg
for k<3:
 m=10000<<n-k
 s=[1]*m
 c=0
 for i in 2..m,s[i]:
  c+=1
  for j in i*2..m by i: s[j]=0
 "Primes up to {m:8} {c:8}"
