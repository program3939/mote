m=2**13-1
q(c,l,r)=
 s=c==m
 p=m&~(c|l|r)
 while p:
  b=p&-p
  p-=b
  s+=q(c|b,(l|b)*2,(r|b)//2)
 s
q(0,0,0)
