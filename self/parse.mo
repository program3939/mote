# lexer and parser.  Loop variables get unique names here, everything else is resolved by infer.mo
use ast
set(s)=
 m={}
 for w in s.split(): m[w]=1
 m
QUANT=set "sum prod max min count any all argmax argmin sort"
KEY=set "for while if elif else in and or not return break continue struct use nil global pass sum prod max min count any all argmax argmin"
PREFIX=set "len sqrt abs int float str floor ceil chr sort rev ones exp log sin cos tan atan put pop keys vals copy trim upper lower read exit bytes clear bits tally"
TYPED=set "u8 u16 i32 u32 i64 f32 f64"
OP3=set "**= //= ..= <<= >>= >>>"
OP2=set "** // .. == != <= >= << >> += -= *= /= %= &= |= ^="
BIN=[set "or",set "and",set "",set "== != < <= > >= in",set "|",set "^",set "&",set "<< >> >>>",set "+ -",set "* / // %"]
CMP=3
ADD=8
EFFECT=set "call red comp block"
struct Tk k v i f ln sp
struct Fn name ps body loc ln id
tk(k,v,ln,sp)=Tk(k,v,0,0.0,ln,sp)
digit(c)=c>='0' and c<='9'
alpha(c)=c>='a' and c<='z' or c>='A' and c<='Z' or c=='_'
word(c)=alpha c or digit c or c>127
hexd(c)=digit c?c-48:c>='a' and c<='f'?c-87:c>='A' and c<='F'?c-55:-1
unesc(b)=
 if not "\\" in b: return b
 r=""
 i=0
 while i<len b:
  c=b[i]
  if c!='\\':
   r+=chr c
   i+=1
   continue
  i+=1
  c=b[i]
  if c=='x':
   if i+2>=len b or hexd b[i+1]<0 or hexd b[i+2]<0: fail "bad \\x in a string"
   c=hexd b[i+1]*16+hexd b[i+2]
   i+=2
  else: c=c=='n'?10:c=='t'?9:c=='r'?13:c=='0'?0:c=='e'?27:c
  r+=chr c
  i+=1
 r
utf(c)=c<192?1:c<224?2:c<240?3:4
# digits of a whole number, wrapping like all integers
whole(t)=
 v=0
 for c in t: v=v*10+c-48
 v
number(t,ln,sp)=
 t=t.replace("_","")
 r=tk("num","",ln,sp)
 if len t>2 and t[0]=='0' and (t[1]=='x' or t[1]=='b'):
  for c in t[2:]: r.i=r.i*(t[1]=='x'?16:2)+hexd c
 elif "." in t or "e" in t or "E" in t:
  r.f=float t
  if not "." in t and r.f<9223372036854775808. and r.f==floor r.f: r.i=int r.f
  else: r.v="f"
 else: r.i=whole t
 if r.v=="": r.f=float r.i
 r
lex(src)=
 out=[tk("","",0,0)]
 out=out[:0]
 ind=[0]
 dep=0
 ln=0
 for line in src.split("\n"):
  ln+=1
  n=len line
  p=0
  w=0
  while p<n and (line[p]==' ' or line[p]=='\t'):
   w=line[p]==' '?w+1:(w//8+1)*8
   p+=1
  if p>=n or line[p]=='#': continue
  if dep==0:
   if w>last ind:
    ind.push(w)
    out.push(tk("INDENT","",ln,0))
   while w<last ind:
    pop ind
    out.push(tk("DEDENT","",ln,0))
   if w!=last ind: fail "line {ln}: inconsistent indentation"
  while p<n:
   c=line[p]
   sp=p>0 and (line[p-1]==' ' or line[p-1]=='\t')
   if c==' ' or c=='\t':
    p+=1
    continue
   if c=='#': break
   if c=='"':
    q=p+1
    d=0
    while 1:
     if q>=n: fail("line {ln}: unclosed string"+(d?" (write \{\{ for a literal brace)":""))
     c=line[q]
     if c=='\\':
      q+=2
      continue
     if (c=='{' or c=='}') and q+1<n and line[q+1]==c and d==0:
      q+=2
      continue
     if c=='{': d+=1
     elif c=='}': d-=d>0
     elif c=='"':
      if d==0: break
      q+=1
      while q<n and line[q]!='"': q+=1+(line[q]=='\\')
     q+=1
    out.push(tk("str",line[p+1:q],ln,sp))
    p=q+1
    continue
   q=p
   c1=p+1<n?line[p+1]:0
   if digit c or c=='.' and digit c1:
    if c=='0' and (c1=='x' or c1=='b') and p+2<n and (line[p+2]=='_' or hexd line[p+2]>=0 and (c1=='x' or hexd line[p+2]<2)):
     q=p+2
     while q<n and (line[q]=='_' or hexd line[q]>=0 and (c1=='x' or hexd line[q]<2)): q+=1
    else:
     while q<n and (digit line[q] or line[q]=='_'): q+=1
     if q<n and line[q]=='.' and (q==p or not (q+1<n and (line[q+1]=='.' or alpha line[q+1]))):
      q+=1
      while q<n and digit line[q]: q+=1
     if q<n and (line[q]=='e' or line[q]=='E'):
      e=q+1
      if e<n and (line[e]=='+' or line[e]=='-'): e+=1
      if e<n and digit line[e]:
       while e<n and digit line[e]: e+=1
       q=e
    out.push(number(line[p:q],ln,sp))
   elif alpha c:
    while q<n and word line[q]: q+=1
    t=line[p:q]
    out.push(tk(t in KEY?"kw":"id",t,ln,sp))
   elif c=='\'' and (c1=='\\'?p+3<n and line[p+2+utf line[p+2]]=='\'':c1!='\'' and p+1+utf c1<n and line[p+1+utf c1]=='\''):
    q=p+1+(c1=='\\'?1+utf line[p+2]:utf c1)
    y=tk("num","",ln,sp)
    u=unesc line[p+1:q]
    y.i=u[0]
    y.f=float y.i
    out.push(y)
    q+=1
   else:
    q=line[p:p+4]==">>>=" and 0?p+4:line[p:p+3] in OP3?p+3:line[p:p+2] in OP2?p+2:c in "+-*/%&|^~<>=()[]\{\},:;?."?p+1:p
    if q==p: fail "line {ln}: unexpected character {quoted line[p:p+utf c]}"
    if c in "([\{": dep+=1
    if c in ")]\}": dep-=1
    out.push(tk("op",line[p:q],ln,sp))
   p=q
  if dep==0: out.push(tk("NL","",ln,0))
 while len ind>1:
  pop ind
  out.push(tk("DEDENT","",0,0))
 out.push(tk("EOF","",0,0))
 out
T=[tk("","",0,0)]
P=0
SC={"":""}
QL={"":1}
QL=nil
AS={"":1}
INF=0
FG={"":1}
FNAMES={"":1}
GPRE={"":1}
HEAD=0
PATH="."
LIB=""
FUNCS=[Fn("",[""],[nd("","",[],0)],{"":1},0,0)]
FUNCS=FUNCS[:0]
FIX={"":0}
STRUCTS={"":[""]}
SNAMES=[""]
SNAMES=SNAMES[:0]
USED={"":1}
UID=0
perr(m)=
 t=T[P]
 ln=t.ln?t.ln:T[P-1].ln
 v=t.k=="num"?(t.v=="f"?str t.f:str t.i):quoted t.v
 fail("line {ln}: {m}"+(t.k=="num" or t.k=="str" or t.v!=""?", found {v}":""))
pk(o)=T[min(P+o,len T-1)]
at1(v,o)=
 t=pk o
 (t.k=="op" or t.k=="kw") and t.v==v
is(v)=at1(v,0)
eat(v)=
 global P
 if at1(v,0):
  P+=1
  return 1
 0
need(v)=
 if not eat v: perr "expected {quoted v}"
isid(o)=pk(o).k=="id"
ident()=
 global P
 if not isid 0: perr "expected a name"
 P+=1
 T[P-1].v
line_()=pk(0).ln
fresh(n)=
 global UID
 UID+=1
 "{n}.{UID}"
opat(i,v)=T[i].k=="op" and T[i].v==v
kind(t,s)=t.k in s
ENDS=set "NL DEDENT"
isfunc(i)=
 if not (T[min(i,len T-1)].k=="id" and at1("(",i+1-P)): return 0
 d=0
 i+=1
 while 1:
  t=T[i]
  if t.k=="NL" or t.k=="EOF": return 0
  if t.k=="op" and t.v=="(": d+=1
  if t.k=="op" and t.v==")":
   d-=1
   if d==0: return opat(i+1,"=")
  i+=1
 0
program()=
 global FNAMES
 f=copy FNAMES
 for i<len T-1: if T[i].k=="id" and opat(i+1,"(") and (i==0 or T[i-1].k in ENDS) and isfunc i: f[T[i].v]=1
 FNAMES=f
 for i,t in T: if t.k=="kw" and t.v=="struct" and not T[i+1].v in STRUCTS: newstruct(T[i+1].v,[""][:0])
 out=nolist()
 while pk(0).k!="EOF": pline out
 out
nolist()=[nd("","",[],0)][:0]
newstruct(n,f)=
 if not n in STRUCTS: SNAMES.push(n)
 STRUCTS[n]=f
pline(out)=
 global P
 while 1:
  out+=stmt()
  if eat ";":
   if pk(0).k=="NL": break
   continue
  break
 k=pk(0).k
 if k=="NL": P+=1
 elif k!="DEDENT" and k!="EOF" and not T[P-1].k in ENDS: perr "syntax error"
suite()=
 global P
 out=nolist()
 if pk(0).k=="NL":
  P+=1
  if pk(0).k!="INDENT": perr "expected an indented block"
  P+=1
  while pk(0).k!="DEDENT": pline out
  P+=1
  return out
 while 1:
  out+=stmt()
  if is ";":
   P+=1
   continue
  break
 out
text(f)=
 s=read f
 if s.starts("\xef\xbb\xbf"): s=s[3:]
 "\r" in s?s.replace("\r\n","\n").replace("\r","\n"):s
usemod(n)=
 global T,P,SC,QL,AS,INF,FNAMES,GPRE,HEAD
 USED[n]=1
 f="{PATH}/{n}.mo"
 if not has(f):
  f="{LIB}/{n}.mo"
  if not has(f): perr "module {n} not found"
 t0,p0,sc,ql,as0,in0=T,P,SC,QL,AS,INF
 fn,gp,hd=FNAMES,GPRE,HEAD
 T=lex text f
 P=0
 SC={}
 QL=nil
 AS={}
 INF=0
 FNAMES={}
 GPRE={}
 HEAD=0
 r=program()
 fn=copy fn
 for k in FNAMES: fn[k]=1
 for k in AS: as0[k]=1
 T,P,SC,QL,AS,INF=t0,p0,sc,ql,as0,in0
 FNAMES,GPRE,HEAD=fn,gp,hd
 r
stmt()=
 global P,SC
 ln=line_()
 t=pk 0
 v=t.v
 r=nolist()
 if t.k=="kw":
  if v=="pass":
   P+=1
   return r
  if v=="use":
   P+=1
   n=ident()
   if n in USED: return r
   return usemod n
  if v=="struct":
   P+=1
   n=ident()
   f=[""][:0]
   while isid 0:
    f.push(ident())
    _=eat ","
   newstruct(n,f)
   return r
  if v=="global":
   P+=1
   g=[ident()]
   while eat ",": g.push(ident())
   if INF: for x in g: FG[x]=1
   return r
  if v=="while":
   P+=1
   c=cond()
   need ":"
   return [nd("while","",[c,L suite()],ln)]
  if v=="if":
   P+=1
   return [ifrest ln]
  if v=="for":
   P+=1
   sv=copy SC
   g=gens()
   need ":"
   b=suite()
   SC=sv
   return [nd("for","",[L g,L b],ln)]
  if v=="return":
   P+=1
   k=pk(0).k
   if k=="NL" or k=="DEDENT" or k=="EOF" or is ";": return [nd("return","",[nil],ln)]
   return [nd("return","",[tup(exprlist(),ln)],ln)]
  if v=="break" or v=="continue":
   P+=1
   return [nd(v,"",[],ln)]
 if not INF and QL==nil and isfunc P:
  funcdef()
  return r
 e=exprlist()
 t=pk 0
 v=t.v
 if t.k=="op" and v=="=":
  tg=[e]
  while eat "=": tg.push(exprlist())
  val=pop tg
  for t in rev tg:
   t=[x in t: target x]
   t=[q in t: q.k=="var" and q.s=="_"?var(discard(),ln):q]
   r.push(nd("set","",[L t,L(len t>1?val:[tup(val,ln)])],ln))
   if len val==1 and t[0].k=="var" and val[0].k!="num" and val[0].k!="str": val=[t[0]]
  return r
 if t.k=="op" and len v>1 and v[-1]=='=' and not v in NOAUG:
  P+=1
  x=tup(exprlist(),ln)
  if len e!=1: perr "bad target"
  return [nd("aug",v[:len v-1],[target e[0],nil,x],ln)]
 [nd("expr","",[L e],ln)]
NOAUG=set "== != <= >= ..="
discard()=
 n=fresh "_"
 AS[n]=1
 n
cond()=
 global HEAD
 h=HEAD
 HEAD=1
 c=expr()
 HEAD=h
 c
ifrest(ln)=
 global P
 c=cond()
 need ":"
 a=suite()
 b=nolist()
 q=P
 if pk(0).k=="NL" and (at1("else",1) or at1("elif",1)): P+=1
 if is "elif":
  l2=line_()
  P+=1
  b=[ifrest l2]
 elif eat "else":
  need ":"
  b=suite()
 else: P=q
 nd("if","",[c,L a,L b],ln)
exprlist()=
 r=[expr()]
 while eat ",": r.push(expr())
 r
tup(r,ln)=len r==1?r[0]:nd("tup","",[L r],ln)
target(t)=
 if t.k=="tup": return nd("tup","",[L [x in t.a[0].a: target x]],t.ln)
 if t.k=="var":
  n=t.s
  if QL!=nil and not "." in n and not n in QL:
   u=fresh n
   QL[n]=1
   SC[n]=u
   return var(u,t.ln)
  AS[n]=1
  return t
 if t.k!="idx" and t.k!="fld": perr "bad assignment target"
 t
funcdef()=
 global SC,AS,INF,FG
 ln=line_()
 name=ident()
 need "("
 ps=[""][:0]
 while not eat ")":
  ps.push(ident())
  _=eat ","
 need "="
 sc=SC
 as0=AS
 SC={}
 AS={}
 for p in ps: AS[p]=1
 INF=1
 FG={}
 if pk(0).k!="NL": body=[nd("expr","",[L exprlist()],ln)]
 else: body=suite()
 if name in FIX: fail "line {ln}: {name} is defined twice"
 loc={}
 for k in AS: if not k in FG: loc[k]=1
 FIX[name]=len FUNCS
 FUNCS.push(Fn(name,ps,body,loc,ln,len FUNCS+1))
 SC=sc
 AS=as0
 INF=0
# --- generators
ATOMS=set "id num str"
gens()=
 global P
 g=nolist()
 first=1
 while 1:
  ln=line_()
  v=pk(0).v
  if isid 0 and not (not first and v in FNAMES and pk(1).k in ATOMS and not at1("in",1)) and (first or not known v or names_in 0):
   names=[ident()]
   if is "," and names_in(-1): while eat ",": names.push(ident())
   if is "<" or is "<=":
    inc=is "<="
    P+=1
    hi=level ADD
    g.push(rng(bind names[0],num(0,0),hi,nil,inc,ln))
   elif eat "in":
    lo=level ADD
    if is ".." or is "..=":
     inc=is "..="
     P+=1
     hi=level ADD
     st=nd("","",[],0)
     st=nil
     if pk(0).k=="id" and pk(0).v=="by":
      P+=1
      st=level ADD
     g.push(rng(bind names[0],lo,hi,st,inc,ln))
    else: g.push(nd("each","",[L [n in names: S(bind n)],lo],ln))
   else: g.push(nd("inf",bind names[0],[],ln))
  else: g.push(nd("if","",[expr()],ln))
  first=0
  _=eat ","
  k=pk(0).k
  if is ":" or is ")" or is "]" or k=="NL" or k=="EOF" or is ";": break
 g
names_in(o)=
 i=P+o
 if T[i].k!="id": return 0
 while opat(i+1,",") and T[i+2].k=="id": i+=2
 T[i+1].k=="kw" and T[i+1].v=="in" and (i>P+o or not known T[i].v)
known(n)=n in SC or n in AS
bind(n)=
 u=fresh n
 SC[n]=u
 u
genstart()=
 if not isid 0: return 0
 n=pk(0).v
 r=at1("<",1) or at1("<=",1) or at1("in",1)
 if r and HEAD and (known n or n in GPRE): return 0
 if r or names_in 0: return 1
 not n in FNAMES and (isid 1 or at1(":",1)) and not known n and not n in GPRE and not n in PREFIX
# is there a colon on this level?  m: a sort without parentheses, which ends at ; and =
hascolon(m)=
 d=0
 q=0
 i=P
 while 1:
  t=T[i]
  if t.k=="EOF" or t.k=="NL": return 0
  if t.k=="op":
   v=t.v
   if m and d==0 and (v==";" or v=="="): return 0
   if v=="(" or v=="[" or v=="\{": d+=1
   elif v==")" or v=="]" or v=="\}":
    if d==0: return 0
    d-=1
   elif v=="?" and d==0: q+=1
   elif v==":" and d==0:
    if q==0: return 1
    q-=1
  i+=1
 0
quant(kind)=
 global P,SC,QL
 sc=copy SC
 ql=QL
 QL={}
 g=gens()
 ln=line_()
 b=nolist()
 if eat ":":
  if pk(0).k=="NL": b=suite()
  else:
   while 1:
    q=P
    s1=copy SC
    q1=copy QL
    r=stmt()
    if len r==1 and r[0].k=="expr":
     P=q
     SC=s1
     QL=q1
     b.push(nd("expr","",[L [expr()]],ln))
     break
    b+=r
    need ";"
 elif kind=="count" or kind=="any": b=[nd("expr","",[L [num(1,0)]],ln)]
 else: perr "expected \":\""
 SC=sc
 QL=ql
 if len b==0 or b[-1].k!="expr": fail "line {ln}: this block must end with a value"
 x=last(b).a[0].a
 if len b==1 and len x==1: return g,x[0]
 g,nd("block","",[L b[:len b-1],tup(x,ln)],ln)
# --- expressions
expr()=
 global P
 c=level 0
 if is "?":
  ln=line_()
  P+=1
  a=expr()
  need ":"
  b=expr()
  return nd("cond","",[c,a,b],ln)
 c
level(l)=
 global P
 if l==len BIN: return unary()
 if l==2:
  if is "not":
   ln=line_()
   P+=1
   return nd("un","not",[nil,level l],ln)
  return level(l+1)
 x=level(l+1)
 while 1:
  t=pk 0
  if l==CMP and is "not" and at1("in",1):
   P+=2
   y=level(l+1)
   x=nd("un","not",[nil,bin("in",x,y,t.ln)],t.ln)
   continue
  if not ((t.k=="op" or t.k=="kw") and t.v in BIN[l]): break
  ln=t.ln
  o=t.v
  P+=1
  r=level(l+1)
  x=bin(o,x,r,ln)
  t=pk 0
  if l==CMP and t.k=="op" and t.v in BIN[l]:
   o2=t.v
   P+=1
   y=level(l+1)
   if any nn in walk r: nn.k in EFFECT:
    v=fresh "c"
    w=fresh "c"
    x=nd("block","",[L [nd("set","",[L [var(v,ln)],L [x.a[1]]],ln),nd("set","",[L [var(w,ln)],L [r]],ln)],bin("and",bin(o,var(v,ln),var(w,ln),ln),bin(o2,var(w,ln),y,ln),ln)],ln)
   else: x=bin("and",x,bin(o2,r,y,ln),ln)
 x
unary()=
 global P
 ln=line_()
 if eat "-":
  x=unary()
  if x.k=="num": return x.s=="f"?flt(-x.f,ln):num(-x.i,ln)
  return nd("un","-",[nil,x],ln)
 if eat "~":
  x=unary()
  return nd("un","~",[nil,x],ln)
 if eat "+": return unary()
 b=postfix()
 if is "**":
  P+=1
  return bin("**",b,unary(),ln)
 b
args_(close)=
 a=nolist()
 while not eat close:
  a.push(expr())
  if not is close: need ","
 a
upto()=
 h=nd("","",[],0)
 h=nil
 if not is "]": h=expr()
 need "]"
 h
postfix()=
 global P
 x=atom()
 while 1:
  ln=line_()
  if is "[":
   P+=1
   if eat ":":
    x=nd("slice","",[x,nil,upto()],ln)
    continue
   ix=[expr()]
   if eat ":":
    x=nd("slice","",[x,ix[0],upto()],ln)
    continue
   while eat ",": ix.push(expr())
   need "]"
   x=nd("idx","",[x,L ix],ln)
  elif is "." and (pk(1).k=="id" or pk(1).k=="kw"):
   n=pk(1).v
   P+=2
   if eat "(": x=callN(n,[x]+args_ ")",ln)
   else: x=nd("fld",n,[x],ln)
  else: break
 x
operand()=
 t=pk 0
 k=t.k
 v=t.v
 k=="num" or k=="str" or k=="id" and (v!="by" or known v) or k=="op" and (v=="[" or v=="\{" or v=="-" or v=="~") or k=="kw" and (v in QUANT or v=="nil")
isspec(s)=
 if s=="q": return 1
 n=len s
 if n>1 and s[0] in "<>^" and (all ii in 1..n: digit s[ii]): return 1
 i=0
 while i<n and digit s[i]: i+=1
 if i+1<n and s[i]=='.' and digit s[i+1]:
  i+=1
  while i<n and digit s[i]: i+=1
 if i<n and s[i] in "xXbde<>": i+=1
 i==n
# "text {expr:spec} text"
string(t,ln)=
 global T,P,SC,QL,HEAD
 r=nolist()
 i=0
 b=""
 while i<len t:
  c=t[i]
  if c=='\\':
   b+=t[i:i+2]
   i+=2
   continue
  if (c=='{' or c=='}') and i+1<len t and t[i+1]==c:
   b+=chr c
   i+=2
   continue
  if c=='{':
   d=1
   j=i+1
   while j<len t and d:
    if t[j] in "([\{": d+=1
    elif t[j] in ")]\}": d-=1
    j+=1
   if d: fail "line {ln}: unclosed \{ in string"
   x=t[i+1:j-1]
   sp=""
   d=0
   q=0
   for k,c in x:
    if c in "([\{": d+=1
    elif c in ")]\}": d-=1
    elif c=='?' and d==0: q+=1
    elif c==':' and d==0:
     if q:
      q-=1
      continue
     if isspec x[k+1:]:
      sp=x[k+1:]
      x=x[:k]
      break
   t0,p0,sc,ql=T,P,SC,QL
   hd=HEAD
   T=lex x
   for y in T: y.ln=ln
   P=0
   e=expr()
   if pk(0).k!="NL": fail "line {ln}: bad expression in string: {x}"
   T,P,SC,QL=t0,p0,sc,ql
   HEAD=hd
   if len b: r.push(S(unesc b))
   b=""
   r.push(L [e,S sp])
   i=j
   continue
  b+=chr c
  i+=1
 if len b: r.push(S(unesc b))
 if len r==0: return nd("str","",[],ln)
 if len r==1 and r[0].k=="$": return nd("str",r[0].s,[],ln)
 nd("fmt","",[L r],ln)
red(v,g,b,ln)=nd("red",v,[nil,L g,b],ln)
atom()=
 global P,HEAD
 t=pk 0
 k=t.k
 v=t.v
 ln=t.ln
 if k=="num":
  P+=1
  return v=="f"?flt(t.f,ln):num(t.i,ln)
 if k=="str":
  P+=1
  return string(v,ln)
 if k=="id":
  P+=1
  isv=known v
  if v=="sort" and not isv:
   if genstart() and hascolon 1:
    g,b=quant "sort"
    return red("sort",g,b,ln)
   if is "(":
    P+=1
    if genstart() and hascolon 0:
     g,b=quant "sort"
     need ")"
     return red("sort",g,b,ln)
    P-=1
  if is "(" and not (isv and T[P].sp):
   P+=1
   a=args_ ")"
   if v=="tally" and not v in FNAMES and len a==1: return tallyN(a[0],ln)
   return callN(v,a,ln)
  if (v in PREFIX or v in FNAMES or v in STRUCTS) and not isv and operand():
   x=unary()
   if v=="tally" and not v in FNAMES: return tallyN(x,ln)
   return callN(v,[x],ln)
  if v in TYPED and is "[":
   P+=1
   n=expr()
   need "]"
   return nd("typed",v,[nil,n],ln)
  return var(v in SC?SC[v]:v,ln)
 if k=="kw":
  P+=1
  if v=="nil": return nd("nil","",[],ln)
  if v in QUANT:
   if is "(":
    P+=1
    if genstart() and hascolon 0:
     g,b=quant v
     need ")"
     return red(v,g,b,ln)
    a=args_ ")"
    return len a>1?nd("nary",v,[nil,L a],ln):nd("redarr",v,[nil,a[0]],ln)
   if genstart():
    g,b=quant v
    return red(v,g,b,ln)
   x=unary()
   return nd("redarr",v,[nil,x],ln)
  if v=="not":
   x=unary()
   return nd("un","not",[nil,x],ln)
 if k=="op" and v=="(":
  P+=1
  h=HEAD
  HEAD=0
  e=args_ ")"
  HEAD=h
  if len e==0: perr "empty parentheses"
  return tup(e,ln)
 if k=="op" and v=="[":
  P+=1
  if isid 0 and hascolon 0:
   g,b=quant "comp"
   need "]"
   return nd("comp","",[L g,b],ln)
  return nd("lit","",[L args_ "]"],ln)
 if k=="op" and v=="\{":
  P+=1
  m=nolist()
  while not eat "\}":
   a=expr()
   if eat ":": b=expr()
   else: b=num(1,0)
   m.push(L [a,b])
   if not is "\}": need ","
  return nd("map","",[L m],ln)
 perr "unexpected token"
 nd("","",[],0)
# tally x: map from every element to its number of occurrences, without storing x
tallyN(x,ln)=
 m=fresh "m"
 w=fresh "w"
 nd("block","",[L [nd("set","",[L [var(m,ln)],L [nd("map","",[L nolist()],ln)]],ln),nd("for","",[L [nd("each","",[L [S w],x],ln)],L [nd("aug","+",[nd("idx","",[var(m,ln),L [var(w,ln)]],ln),nil,num(1,ln)],ln)]],ln)],var(m,ln)],ln)
parse(src)=
 global T,P,GPRE,SC,AS
 T=lex src
 P=0
 SC={}
 AS={}
 GPRE={}
 for i<len T: if T[i].k=="id" and (i==0 or T[i-1].k in ENDS or T[i-1].k=="INDENT" or T[i-1].v==";" or T[i-1].v=="="):
  j=i
  while opat(j+1,",") and T[j+2].k=="id": j+=2
  if opat(j+1,"="): for q in i..=j: if T[q].k=="id": GPRE[T[q].v]=1
 program()
