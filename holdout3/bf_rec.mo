use la
struct O k b
struct T p t r
pos=0
parse(s)=
 global pos
 b=[]
 while pos<len s:
  c=s[pos]
  pos+=1
  if c==']': break
  if c=='[': b.push(O(c,parse s))
  elif c in "-+<>.": b.push(O(c,[]))
 b
exe(a,t)=
 for o in a:
  k=o.k
  if k=='-': t.t[t.p]=t.t[t.p]-1&255
  elif k=='+': t.t[t.p]=t.t[t.p]+1&255
  elif k=='<':
   if t.p>0: t.p-=1
  elif k=='>':
   t.p+=1
   if t.p>=len t.t: t.t.push(0)
  elif k=='.': t.r=(t.r<<2)+t.t[t.p]
  else: while t.t[t.p]!=0: exe(o.b,t)
run(s)=
 global pos
 pos=0
 t=T(0,[0],0)
 exe(parse s,t)
 t.r
res=0
w="++++++++++[>+++++++>++++++++++>+++>+<<<<-]>++.>+.+++++++..+++.>++.<<+++++++++++++++.>.+++.------.--------.>+.>."
p=">++[<+++++++++++++>-]<[[>+>+<<-]>[<+>-]++++++++[>++++++++<-]>.[-]<<>++++++++++[>++++++++++[>++++++++++[>++++++++++[>++++++++++[>++++++++++[>++++++++++[-]<-]<-]<-]<-]<-]<-]<-]++++++++++."
for i<1000: _=run w
t=time
res=wrap(res+run p)
"{res} {time-t:.4}"
