use la
struct N k n s l r
program(n)=
 s="v0 = 1\n"
 for i<10: s+="v{i+1} = v{i} + {i+1}\n"
 for i<n:
  v=i+10
  s+="v{v} = v{v-1} + "
  k=rnd 10
  if k==0: s+="(v{v-1} / 3) * 4 - {i} / (3 + (18 - v{v-2})) % v{v-3} + 2 * ((9 - v{v-6}) * (v{v-5} + 7))"
  elif k==1: s+="v{v-1} + (v{v-2} + v{v-3}) * v{v-4} - (v{v-5} / v{v-6})"
  elif k==2: s+="(3789 - (((v{v-7})))) + 1"
  elif k==3: s+="4/2 * (1-3) + v{v-9}/v{v-5}"
  elif k==4: s+="1+2+3+4+5+6+v{v-1}"
  elif k==5: s+="(99999 / v{v-3})"
  elif k==6: s+="0 + 0 - v{v-8}"
  elif k==7: s+="((((((((((v{v-6})))))))))) * 2"
  elif k==8: s+="{i} * (v{v-1}%6)%7"
  else: s+="(1)/(0-v{v-5}) + (v{v-7})"
  s+="\n"
 s
struct P s p c
step(p)=
 p.p+=1
 p.c=p.p>=len p.s?0:p.s[p.p]
space(p)=
 while p.c==32 or p.c==9 or p.c==10 or p.c==13: step p
digit(c)=c>='0' and c<='9'
letter(c)=c>='a' and c<='z' or c>='A' and c<='Z'
expr(p)=
 a=term p
 while 1:
  space p
  if p.c!='+' and p.c!='-': return a
  o=p.c
  step p
  a=N(o,0,"",a,term p)
term(p)=
 a=factor p
 while 1:
  space p
  if p.c!='*' and p.c!='/' and p.c!='%': return a
  o=p.c
  step p
  a=N(o,0,"",a,factor p)
factor(p)=
 space p
 b=p.p
 if digit p.c:
  while digit p.c: step p
  return N('n',int p.s[b:p.p],"",nil,nil)
 if letter p.c:
  while letter p.c or digit p.c: step p
  v=p.s[b:p.p]
  space p
  if p.c=='=':
   step p
   return N('=',0,v,expr p,nil)
  return N('v',0,v,nil,nil)
 if p.c=='(':
  step p
  a=expr p
  space p
  if p.c==')': step p
  return a
 step p
 N('n',0,"",nil,nil)
parse(s)=
 p=P(s,0,s[0])
 r=[]
 while p.c:
  space p
  if not p.c: break
  r.push(expr p)
  space p
 r
