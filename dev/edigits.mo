use big
f(k)=k>0 and (k*log k-k+.5*log(2*pi*k))/log 10>=n+50
sm(a,b)=
 if b==a+1: return Big_int 1,Big_int b
 m=(a+b)//2
 p,q=sm(a,m)
 r,s=sm(m,b)
 p*s+r,q*s
n=arg
a=0
b=1
while not f b:
 a=b
 b*=2
while b-a>1:
 m=(a+b)//2
 if f m: b=m
 else: a=m
p,q=sm(0,b-1)
s=str((p+q)*Big_int(10)**(n-1)//q)
for i in 0..n by 10: "{s[i:min(n,i+10)]:10}\t:{min(n,i+10)}"
