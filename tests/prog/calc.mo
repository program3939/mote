src=""
p=0
expr()=
 v=term()
 while p<len src and src[p] in "+-":
  o=next()
  w=term()
  v=o=='+'?v+w:v-w
 v
term()=
 v=atom()
 while p<len src and src[p] in "*/":
  o=next()
  w=atom()
  v=o=='*'?v*w:v//w
 v
next()=
 global p
 p+=1
 src[p-1]
atom()=
 global p
 if src[p]=='(':
  p+=1
  v=expr()
  p+=1
  return v
 if src[p]=='-':
  p+=1
  return -atom()
 v=0
 while p<len src and src[p]>='0' and src[p]<='9': v=v*10+next()-'0'
 v
for l in lines:
 src=l
 p=0
 "{l} = {expr()}"
