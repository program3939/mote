struct Edge a b w
find(p,x)=
 while p[x]!=x:
  p[x]=p[p[x]]
  x=p[x]
 x
n=500
e=[]
s=99
for i<3000:
 s=(s*48271)%2147483647
 a=s%n
 s=(s*48271)%2147483647
 b=s%n
 s=(s*48271)%2147483647
 e.push(Edge(a,b,s%1000))
e=sort x in e: (x.w,x.a,x.b)
p=[i<n: i]
t=c=0
for x in e:
 a=find(p,x.a)
 b=find(p,x.b)
 if a!=b:
  p[a]=b
  t+=x.w
  c+=1
t,c,len tally [i<n: find(p,i)]
