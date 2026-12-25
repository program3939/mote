n=1e8
s=[i<=n: i>1]
for i in 2..=sqrt n,s[i]: for j in i*i..=n by i: s[j]=0
sum s
