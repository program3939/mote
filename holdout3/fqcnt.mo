n=a=b=0
s=k=j=0
for l in lines:
 if s==0:
  if l[0]!='@': exit 1
  n+=1
  s=1
  k=j=0
 elif s==1:
  if l[0]=='+': s=2
  else:
   k+=1
   a+=len l
 else:
  b+=len l
  j+=1
  if j==k: s=0
"{n} {a} {b}"
