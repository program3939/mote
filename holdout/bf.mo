struct O k b
struct T p t
struct P a b q
i=0
parse(s)=
 global i
 r=[]
 while i<len s:
  c=s[i]
  i+=1
  if c==']': break
  if c=='[': r+=O(c,parse s)
  elif c in "+-<>.": r+=O(c)
 r
out(p,n)=
 if p.q:
  p.a=(p.a+n)%255
  p.b=(p.b+p.a)%255
 else: put chr n
run(a,t,p)=
 for o in a:
  c=o.k
  if c=='-': t.t[t.p]-=1
  elif c=='+': t.t[t.p]+=1
  elif c=='<': t.p-=1
  elif c=='>':
   t.p+=1
   if t.p>=len t.t: t.t.resize(t.p*2)
  elif c=='.': out(p,t.t[t.p])
  else: while t.t[t.p]>0: run(o.b,t,p)
exe(s,p)=
 global i
 i=0
 run(parse s,T(0,[0]),p)
 p.b<<8|p.a
q=P(0,0,1)
for c in "Hello World!\n": out(q,c)
if exe("++++++++[>++++[>++>+++>+++>+<<<<-]>+>+>->>+[<]<-]>>.>---.+++++++..+++.>>.<-.<.+++.------.--------.>>+.>++.",P(0,0,1))!=q.b<<8|q.a: exit 1
p=P(0,0,len args>1)
c=exe(read args[0],p)
if p.q: "Output checksum: {c}"
