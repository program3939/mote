struct T k s
lex(s)=
 r=[]
 i=0
 while i<len s:
  c=s[i]
  j=i
  if c>='0' and c<='9':
   while j<len s and s[j]>='0' and s[j]<='9': j+=1
   r+=T(1,s[i:j])
  elif c>='a' and c<='z' or c=='_':
   while j<len s and (s[j]>='a' and s[j]<='z' or s[j]=='_' or s[j]>='0' and s[j]<='9'): j+=1
   r+=T(2,s[i:j])
  elif c==' ' or c=='\n': j+=1
  else:
   j+=1
   r+=T(3,s[i:j])
  i=j
 r
s="let foo_1 = (bar + 42) * baz9 - 1234567;\nif x >= 10 {{ call(y, z, 5); }}\n"*4000
n=0
c={}
for q<5:
 a=lex s
 n+=len a
 for t in a: if t.k==2: c[t.s]+=1
 n+=sum(t in a,t.k==1: int t.s)
n,len c,c["foo_1"]
