# type inference: whole program, no annotations.  Types live in cells that are unified (references) or promoted (numbers: bit -> natural of b bits -> int -> float).
# The bit width is part of the type: b < 63 means never negative and below 2^b, 63 means any int.  Functions are specialised per incompatible argument types
# cell: k in i f S L X M R T N V or "" for unknown, a parts, n struct name, fix element type of a typed list
use parse
struct C up k b a n fix id
struct Inst f name ps vars ret ty pst site calls cl round alloc loops hot quiet
cid=0
nocells()=[C(nil,"",0,[],"","",0)][:0]
cell(k,b,a,n)=
 global cid
 cid+=1
 C(nil,k,b,a,n,"",cid)
new()=cell("",0,nocells(),"")
news(n)=
 r=nocells()
 for i<n: r.push(new())
 r
F(c)=
 if c==nil: return new()
 while c.up!=nil: c=c.up
 c
KN={"i":"int","f":"float","S":"string","L":"list","X":"matrix","M":"map","R":"struct","T":"tuple","N":"nil","V":"nothing","":"unknown"}
show(c)=show1(c,0)
show1(c,d)=
 c=F c
 if d>3: return ".."
 if c.k=="R": return c.n
 r=KN[c.k]
 if len c.a: r+="("+[x in c.a: show1(x,d+1)].join(", ")+")"
 r
REFS=set "L X M R"
REFN=set "L X M R N"
NUMS=set "i f"
step(b)=b<=1?1:b<=8?8:b<=16?16:b<=31?31:b<=32?32:b<=48?48:b<=62?62:63
I(b)=cell("i",step b,nocells(),"")
FL()=cell("f",0,nocells(),"")
SS()=cell("S",0,nocells(),"")
VV()=cell("V",0,nocells(),"")
lof(x)=cell("L",0,[x],"")
bl(v)=
 r=0
 while v:
  v=v>>>1
  r+=1
 r
inst0(f,n)=Inst(f,n,news len f.ps,{},new(),{},{},{},{},[],-1,0,0,0,0)
PSN=set "arg args input lines words ints line time inf pi"
pseudo(n)=n=="arg"?I 63:n=="input" or n=="line"?SS():n=="args" or n=="lines" or n=="words"?lof SS():n=="ints"?lof I 63:FL()
MATH=set "sqrt exp log sin cos tan atan atan2 pow"
fixcell(q,t)=
 q.k=t=="f32" or t=="f64"?"f":"i"
 q.b=t=="u8"?8:t=="u16"?16:t=="u32"?32:q.k=="i"?63:0
 q.fix=t
varnames(x,m)=
 for n in walk x: if n.k=="var": m[n.s]=1
# d=[i<n: .. d[i-1] ..] as the first assignment of d fills d in order, reading its own earlier elements
recurrences(body,known)=
 out={}
 for st in walk L body:
  if st.k=="aug" and st.a[0].k=="var": known[st.a[0].s]=1
  if st.k!="set": continue
  t=st.a[0].a
  v=st.a[1].a
  if len t==1 and len v==1 and t[0].k=="var" and v[0].k=="comp":
   n=t[0].s
   if not n in known and usesvar(v[0].a[1],n):
    v[0].rec=n
    out[n]=1
  for x in t: if x.k=="var" or x.k=="tup": varnames(x,known)
 out
# give independent lifetimes of a variable their own names, so that a name can be reused with another type
zkeep={"":1}
zrefs={"":nolist()}
zpos={0:0}
zdefs={0:1}
zmulti={"":0}
zcnt=0
targets(st)=
 r=nolist()
 if st.k=="set": for t in st.a[0].a: if t.k=="var": r.push(t)
 r
named(x,v)=
 r=nolist()
 for n in walk x: if n.k=="var" and n.s==v: r.push(n)
 r
splitb(b,loops)=
 global zcnt
 for i,st in b:
  for t in targets st:
   v=t.s
   if v in zkeep or len zrefs[v]<2 or not zmulti[v]: continue
   inside=named(L b[i:],v)
   rhs={}
   for n in walk st.a[1]: if n.k=="var": rhs[n.id]=1
   ids={}
   inr=0
   for n in inside:
    ids[n.id]=1
    if n.id in rhs: inr=1
   p=zpos[t.id]
   rest=0
   aft=0
   for n in zrefs[v]: if not n.id in ids:
    rest=1
    if zpos[n.id]>p: aft=1
   if aft or not rest and not inr: continue
   ok=1
   for lb in loops:
    e=0
    for n in named(lb,v): if not n.id in ids: e=1
    if e or inr:
     fi=st
     fi=nil
     for q in lb.a: if usesvar(q,v):
      fi=q
      break
     if fi==nil or fi==st: ok=0
     else:
      h=0
      for x in targets fi: if x.s==v: h=1
      if not h or usesvar(fi.a[1],v): ok=0
   if not ok: continue
   zcnt+=1
   dot=v.find(".")
   u="{dot<0?v:v[:dot]}.s{zcnt}"
   new_=nolist()
   for n in inside: if not n.id in rhs: new_.push(n)
   for n in new_: n.s=u
   zrefs[v]=[n in zrefs[v],n.s==v: n]
   zrefs[u]=new_
   m=0
   for n in new_: if n.id in zdefs: m+=1
   zmulti[u]=m
  if st.k=="if":
   splitb(st.a[1].a,loops)
   splitb(st.a[2].a,loops)
  elif st.k=="for": splitb(st.a[1].a,loops+[st.a[1]])
  elif st.k=="while": splitb(st.a[1].a,loops+[L([st.a[0]]+st.a[1].a)])
split_(body,keep,params)=
 global zkeep,zrefs,zpos,zdefs,zmulti,zcnt
 zkeep=keep
 zrefs={}
 zpos={}
 zdefs={}
 zmulti={}
 zcnt=0
 ord=nolist()
 for n in walk L body: if n.k=="var":
  zpos[n.id]=len ord
  ord.push(n)
  if not n.s in zrefs: zrefs[n.s]=nolist()
  zrefs[n.s].push(n)
 for n in walk L body: for t in targets n: zdefs[t.id]=1
 for n in ord: if n.id in zdefs: zmulti[n.s]+=1
 for v in keys zmulti: zmulti[v]=zmulti[v]>1 or v in params
 splitb(body,nolist())
# --- state
INSTS={"":[inst0(Fn("",[""],nolist(),{"":1},0,0),"")][:0]}
FIELDS={"":{"":new()}}
FORD={"":[""]}
SHARED={"":1}
NILABLE={"":1}
MAIN=inst0(Fn("",[""],nolist(),{"":1},0,0),"")
CUR=MAIN
GL={"":1}
GUESS=0
SHRINKS=0
OPEN=0
CHG=0
PAS=0
fixtail(b)=
 if len b==0: return b
 x=last b
 h=b[:len b-1]
 if x.k=="expr":
  v=x.a[0].a
  r=nd("return","",[len v==1?v[0]:nd("tup","",[L v],x.ln)],x.ln)
  r.i=1
  return h+[r]
 if x.k=="if" and len x.a[2].a: return h+[nd("if","",[x.a[0],L fixtail x.a[1].a,L fixtail x.a[2].a],x.ln)]
 b
infer(main,again)=
 global INSTS,FIELDS,FORD,SHARED,NILABLE,MAIN,CUR,GL,GUESS,OPEN,CHG,PAS
 INSTS={}
 FIELDS={}
 FORD={}
 for f in FUNCS: INSTS[f.name]=[MAIN][:0]
 for n in SNAMES:
  m={}
  for f in STRUCTS[n]: m[f]=new()
  FIELDS[n]=m
  FORD[n]=STRUCTS[n]
 SHARED={}
 NILABLE={}
 GUESS=0
 OPEN=0
 MAIN=inst0(Fn("main",[""][:0],main,AS,0,0),"main")
 CUR=MAIN
 GL=AS
 if not again:
  used={}
  for f in FUNCS: for n in walk L f.body:
   if n.k=="var" and not n.s in f.loc: used[n.s]=1
   if n.k=="set": for t in targets n: if not t.s in f.loc: used[t.s]=1
  keep=recurrences(main,{})
  for k in used: keep[k]=1
  split_(main,keep,[""])
  for f in FUNCS:
   know={}
   for k in used: if not k in f.loc: know[k]=1
   keep=copy know
   for p in f.ps: know[p]=1
   for k in recurrences(f.body,know): keep[k]=1
   split_(f.body,keep,f.ps)
   f.body=fixtail f.body
 PAS=0
 while 1:
  CHG=0
  OPEN=0
  _=inst MAIN
  GUESS=0
  if not CHG:
   if not OPEN: break
   GUESS=1
  PAS+=1
  if PAS>=60: fail "internal: type inference did not converge"
bad(e,m)=fail "line {e.ln}: {m}"
clash(e,d,c)=bad(e,"{show c} used where {show d} is expected")
# --- cells
# value of type c goes into a place of type d
flow(d,c,e)=
 global CHG
 d=F d
 c=F c
 if d==c or c.k=="": return 0
 if c.k=="i" or c.k=="f" or c.k=="S" or c.k=="V":
  if d.k=="":
   d.k=c.k
   d.b=c.b
   CHG=1
  elif d.fix!="":
   if d.k!="f" and c.k=="f" or not c.k in NUMS: bad(e,"cannot store {show c} in a typed array")
  elif d.k==c.k:
   if c.b>d.b:
    d.b=c.b
    CHG=1
  elif d.k=="i" and c.k=="f":
   d.k="f"
   d.b=0
   CHG=1
  elif not (d.k=="f" and c.k=="i"): clash(e,d,c)
 elif c.k=="T":
  if d.k=="":
   d.k="T"
   d.a=news len c.a
   CHG=1
  if d.k!="T" or len d.a!=len c.a: clash(e,d,c)
  for i,y in c.a: _=flow(d.a[i],y,e)
 elif c.k=="N":
  if d.k=="":
   d.k="N"
   CHG=1
  elif not d.k in REFN: bad(e,"nil used where {show d} is expected")
  elif d.k=="R": NILABLE[d.n]=1
 else: _=unify(d,c,e)
 0
unify(d,c,e)=
 global CHG
 d=F d
 c=F c
 if d==c: return 0
 if d.k=="N" or c.k=="N":
  if d.k=="R": NILABLE[d.n]=1
  if c.k=="R": NILABLE[c.n]=1
 if (d.k=="" or d.k=="N") and not (d.k=="N" and c.k!="" and not c.k in REFN):
  if d.k!=c.k: CHG=1
  d.up=c
  return 0
 if (c.k=="" or c.k=="N") and not (c.k=="N" and not d.k in REFN):
  if d.k!=c.k: CHG=1
  c.up=d
  return 0
 if d.k in NUMS and c.k in NUMS:
  if (d.fix!="" or c.fix!="") and d.fix!=c.fix: bad(e,"typed arrays of different element types")
  if d.k!=c.k or d.b!=c.b: CHG=1
  f=d.k=="f" or c.k=="f"
  c.b=f?0:max(c.b,d.b)
  c.k=f?"f":"i"
  d.up=c
  return 0
 if d.k!=c.k or d.k=="R" and d.n!=c.n or len d.a!=len c.a: clash(e,d,c)
 d.up=c
 for i,x in d.a: _=unify(x,c.a[i],e)
 0
compat(d,c,n)=
 d=F d
 c=F c
 if d==c or d.k=="" or c.k=="" or n>6: return 1
 if d.k=="N" or c.k=="N": return d.k in REFN and c.k in REFN
 if not (d.k==c.k and d.n==c.n and d.fix==c.fix and len d.a==len c.a): return 0
 for i,x in d.a: if not compat(x,c.a[i],n+1): return 0
 1
allcompat(p,a)=
 for i,x in p: if i<len a and not compat(x,a[i],0): return 0
 1
# --- functions
inst(i)=
 global CUR
 if i.round==PAS: return 0
 i.round=PAS
 o=CUR
 CUR=i
 for j,p in i.f.ps: _=flow(tvar p,i.ps[j],nil)
 tblock i.f.body
 CUR=o
 0
varof(i,n)=
 if not n in i.vars: i.vars[n]=new()
 i.vars[n]
tvar(n)=
 if "." in n or n in CUR.f.loc: return varof(CUR,n)
 if CUR!=MAIN and n in GL: SHARED[n]=1
 varof(MAIN,n)
isvar(i,n)="." in n or n in i.f.loc or n in GL
tcall(e,name,args)=
 global CHG
 f=FUNCS[FIX[name]]
 if len f.ps!=len args: bad(e,"{name} takes {len f.ps} arguments, got {len args}")
 i=CUR.calls[e.id]
 if i==nil or not allcompat(i.ps,args):
  i=nil
  for q in INSTS[name]: if allcompat(q.ps,args):
   i=q
   break
  if i==nil:
   k=len INSTS[name]
   if k>40: bad(e,"too many specialisations of {name}")
   i=inst0(f,k?"{name}.{k}":name)
   INSTS[name].push(i)
  if not e.id in CUR.calls: CUR.cl.push(e.id)
  CUR.calls[e.id]=i
  CHG=1
 for j,p in i.ps: _=flow(p,args[j],e)
 _=inst i
 i.ret
# --- statements
tblock(b)=
 for x in b: _=tstmt x
tassign(t,c,e)=
 if t.k=="tup":
  c=F c
  if c.k=="": return 0
  if c.k=="T":
   if len c.a!=len t.a[0].a: bad(e,"{len t.a[0].a} names for {len c.a} values")
   for i,x in t.a[0].a: _=tassign(x,c.a[i],e)
  elif c.k=="L": for x in t.a[0].a: _=tassign(x,c.a[0],e)
  else: bad(e,"cannot unpack {show c}")
 elif t.k=="var": _=flow(tvar t.s,c,e)
 else:
  if t.k=="idx" and F(ty t.a[0]).k=="S": bad(t,"strings cannot be modified")
  _=flow(ty t,c,e)
 0
OPN={"+":"add","-":"sub","*":"mul","//":"div","/":"div","%":"mod","**":"pow"}
tstmt(x)=
 global OPEN
 k=x.k
 a=x.a
 if k=="set":
  tg=a[0].a
  vs=a[1].a
  if len tg>1 and len vs==1:
   vc=ty vs[0]
   return tassign(nd("tup","",[a[0]],x.ln),vc,x)
  if len tg!=len vs: bad(x,"{len tg} names for {len vs} values")
  cs=[v in vs: ty v]
  for i,t in tg:
   v=vs[i]
   c=cs[i]
   if v.k=="bin" and v.s=="+" and t.k=="var" and v.a[1].k=="var" and v.a[1].s==t.s and F(c).k=="i" and F(ty v.a[2]).b<=16 and F(tvar t.s).b<63: c=I 62
   _=tassign(t,c,x)
 elif k=="aug":
  t=a[0]
  v=a[2]
  o=x.s
  tc=ty t
  vc=ty v
  T1=F tc
  Q=F vc
  if T1.k=="R" and T1.n+"_"+OPN[o] in FIX:
   x.k="set"
   x.s=""
   x.a=[L [t],L [bin(o,t,v,x.ln)]]
   return tstmt x
  if o=="+" and T1.k=="L":
   if Q.k=="L" and (not F(T1.a[0]).k in REFN or compat(T1,Q,0)):
    _=unify(T1,Q,x)
    x.s="extend"
   else:
    _=flow(T1.a[0],vc,x)
    x.s="push"
   return 0
  if o=="+" and T1.k=="" and (Q.k=="R" or Q.k=="T" or Q.k=="M") and not (Q.k=="R" and Q.n+"_add" in FIX):
   r=site(x,"L",1)
   _=flow(r.a[0],vc,x)
   _=flow(tc,r,x)
   x.s="push"
   return 0
  if o=="extend":
   _=unify(T1,Q,x)
   return 0
  if o=="push":
   _=flow(T1.a[0],vc,x)
   return 0
  if T1.k=="" and not GUESS:
   if Q.k!="": OPEN=1
   return 0
  if T1.k=="" and Q.k!="":
   r=Q.k=="i"?(Q.b<=16 and o=="+"?I 62:I 63):vc
   if Q.k=="i": T1=F r
  else: r=arith(x,o,tc,vc)
  if o=="+" and F(r).k=="i" and Q.b<=16 and T1.b<63: r=I 62
  _=tassign(t,r,x)
 elif k=="expr":
  for j<len a[0].a:
   q=shown a[0].a[j]
   a[0].a[j]=q
   _=ty q
 elif k=="if":
  _=ty a[0]
  tblock a[1].a
  tblock a[2].a
 elif k=="while":
  _=ty a[0]
  tblock a[1].a
 elif k=="for":
  tgens(a[0],a[1])
  tblock a[1].a
 elif k=="return":
  if CUR==MAIN: bad(x,"return outside a function")
  if a[0]!=nil: _=flow(CUR.ret,ty a[0],x)
 elif k!="break" and k!="continue": bad(x,"statement {k}")
 0
vname(n)=
 d=n.find(".")
 d<0?n:n[:d]
hasname(l,n)=
 for y in l: if y.k=="var" and y.s==n: return 1
 0
tgens(gl,body)=
 gs=gl.a
 for i,g in gs:
  if g.k=="inf":
   n=g.s
   done=0
   rest=L gs[i+1:]
   for q in walk L [body,rest]: if q.k=="idx" and hasname(q.a[1].a,n) and not usesvar(q.a[0],n):
    d=0
    ix=q.a[1].a
    while not (ix[d].k=="var" and ix[d].s==n): d+=1
    bc=F(ty q.a[0])
    if bc.k=="":
     done=2
     break
    if d and bc.k!="X":
     inn={}
     for h in rest.a:
      if h.k=="rng" or h.k=="inf": inn[h.s]=1
      elif h.k=="each": for y in h.a[0].a: inn[y.s]=1
     hit=0
     for y in walk L ix[:d]: if y.k=="var" and y.s in inn: hit=1
     if hit: continue
    if bc.k=="X" or d==0:
     src=nd("dim","",[q.a[0]],g.ln)
     src.i=d
    else: src=nd("dim","",[nd("idx","",[q.a[0],L ix[:d]],g.ln)],g.ln)
    turn(g,"rng",n,[nil,num(0,0),src,nil])
    done=1
    break
   if done==0: bad(g,"cannot infer the range of {vname n}; write {vname n}<n")
   if done==2: continue
  if g.k=="if": _=ty g.a[0]
  elif g.k=="rng":
   lo=g.a[1]
   hi=g.a[2]
   st=g.a[3]
   l=F(ty lo)
   h=F(ty hi)
   if st!=nil: if F(ty st).k=="f": bad(g,"ranges need integers")
   if l.k=="f": bad(g,"ranges need integers")
   if h.k!="i" and h.k!="f" and h.k!="": bad(g,"range bound is a {show h}")
   if l.k=="" or h.k=="": continue
   if st!=nil and st.k=="num" and st.f<0.: b=l.b<63?l.b:hi.k=="num" and hi.f>=(g.i?0.:-1.)?62:63
   else: b=l.b==63?63:h.k=="f" or h.b==63?62:max(h.b,l.b)
   _=flow(tvar g.s,I b,g)
  elif g.k=="each":
   ns=g.a[0].a
   m=len ns
   c=F(ty g.a[1])
   vs=[y in ns: tvar y.s]
   if c.k=="": continue
   if c.k=="L":
    q=F c.a[0]
    if m==1: _=flow(vs[0],q,g)
    elif q.k=="T" and len q.a==m: for j,y in q.a: _=flow(vs[j],y,g)
    elif m==2 and q.k!="":
     _=flow(vs[0],I 32,g)
     _=flow(vs[1],q,g)
   elif c.k=="M":
    _=flow(vs[0],c.a[0],g)
    if m==2: _=flow(vs[1],c.a[1],g)
   elif c.k=="S":
    if m==2: _=flow(vs[0],I 32,g)
    _=flow(vs[-1],I 8,g)
   elif c.k=="X" and m==1: _=flow(vs[0],c.a[0],g)
   else: bad(g,"cannot iterate {show c}")
# --- expressions
ty(e)=
 if not e.id in CUR.ty: CUR.ty[e.id]=new()
 r=tex e
 if r!=nil: CUR.ty[e.id]=r
 CUR.ty[e.id]
nonum(e,c)=
 if c.k!="i" and c.k!="f" and c.k!="": bad(e,"number expected, got {show c}")
none()=
 r=new()
 r=nil
 r
isint(e)=e.k=="num" and e.s==""
arith(e,o,l,r)=
 global OPEN
 l=F l
 r=F r
 if l.k=="" or r.k=="":
  q=r.k==""?l:r
  if q.k!="i" and q.k!="f" and not (q.k=="S" and o=="+"): return none()
  if not GUESS:
   OPEN=1
   return none()
  return q.k=="f" or o=="/"?FL():q.k=="S"?SS():I q.b
 if o=="+" and l.k=="S" and r.k=="S": return SS()
 if o=="+" and l.k=="L" and r.k=="L":
  _=unify(l,r,e)
  return F r
 if o=="*" and l.k=="S" and r.k=="i": return SS()
 if o=="*" and l.k=="L" and r.k=="i": return l
 if not l.k in NUMS or not r.k in NUMS: bad(e,"operator {o} does not work on {show l} and {show r}")
 if o=="/": return FL()
 if l.k=="f" or r.k=="f":
  if o in BITOP: bad(e,"operator {o} needs integers")
  return FL()
 a=l.b
 b=r.b
 na=a<63 and b<63
 c=e.k=="bin" and isint e.a[2]
 v=c?e.a[2].i:0
 if o=="+": return I(na?max(a,b)+1:63)
 if o=="*": return I(na and a+b<=62?a+b:63)
 if o=="//": return I(na?a:63)
 if o=="%": return I(na?min(a,b):b<63?b:63)
 if o=="&": return I(min(a,b))
 if o=="|" or o=="^": return I(max(a,b))
 if o==">>": return I a
 if o==">>>": return I(c and v>0 and v<64?max(1,min(a,64)-v):63)
 if o=="<<": return I(a<63 and c and a+v<=62?a+v:63)
 I 63
BITOP=set "& | ^ << >> >>>"
CMPS=set "== != < <= > >="
# x**y when it stays below 2^62, else -1
cpow(x,y)=
 if x<0 or y<0: return x==-1 and y>=0?(y%2?-1:1):-1
 r=1
 for i<min(y,64):
  if x and r>(1<<62)//x: return -1
  r*=x
 r<1<<62?r:-1
tex(e)=
 k=e.k
 a=e.a
 if k=="num": return e.s=="f"?FL():I(e.i<0 or e.i>=1<<62?63:max(1,bl e.i))
 if k=="str": return SS()
 if k=="nil": return cell("N",0,nocells(),"")
 if k=="fmt":
  for p in a[0].a: if p.k=="[":
   q=shown p.a[0]
   if q!=p.a[0]:
    p.a[0]=q
    _=ty q
  return SS()
 if k=="var":
  n=e.s
  if isvar(CUR,n): return tvar n
  if n in PSN:
   if not n in CUR.pst: CUR.pst[n]=pseudo n
   return CUR.pst[n]
  if n in FIX or n in FIELDS: bad(e,"{n} needs arguments")
  bad(e,"unknown name {n}")
 if k=="bin":
  o=e.s
  l=F(ty a[1])
  r=F(ty a[2])
  if overload(e,o,l,r): return tex e
  if o=="and" or o=="or": return I 1
  if o=="in":
   if r.k=="M": _=flow(r.a[0],l,e)
   elif r.k!="S" and r.k!="L" and r.k!="": bad(e,"in needs a map, list or string")
   return I 1
  if o in CMPS:
   if l.k=="" or r.k=="": return I 1
   if l.k in NUMS and r.k in NUMS or l.k==r.k and (l.k=="S" or l.k=="T"): return I 1
   if l.k in REFN and r.k in REFN and (o=="==" or o=="!="):
    _=flow(l,r,e)
    return I 1
   bad(e,"cannot compare {show l} with {show r}")
  if isint e.a[2]:
   iv=e.a[2].i
   if o=="**" and iv<0: return FL()
   if o=="%" and l.k=="i" and iv>0: return I(max(1,bl(iv-1)))
   if o=="**" and isint e.a[1] and l.k=="i" and r.k=="i":
    pw=cpow(e.a[1].i,iv)
    if pw>=0: return I(bl pw)
  return arith(e,o,l,r)
 if k=="un":
  c=F(ty a[1])
  if e.s=="-" and c.k=="R" and c.n+"_sub" in FIX:
   turn(e,"bin","-",[nil,num(0,e.ln),a[1]])
   return tex e
  if e.s=="not": return I 1
  nonum(e,c)
  return c.k==""?none():c.k=="f"?FL():I 63
 if k=="cond":
  _=ty a[0]
  r=CUR.ty[e.id]
  for x in a[1:]: _=flow(r,ty x,x)
  return none()
 if k=="tup":
  r=F CUR.ty[e.id]
  if r.k=="":
   r.k="T"
   r.a=news len a[0].a
   changed()
  for i,y in a[0].a: if i<len r.a: _=flow(r.a[i],ty y,y)
  return none()
 if k=="lit":
  r=site(e,"L",1)
  for x in a[0].a: _=flow(r.a[0],ty x,x)
  return r
 if k=="mlit":
  r=site(e,"X",1)
  for x in a[0].a: for y in x.a[0].a: _=flow(r.a[0],ty y,y)
  return r
 if k=="map":
  r=site(e,"M",2)
  for p in a[0].a:
   _=flow(r.a[0],ty p.a[0],p.a[0])
   _=flow(r.a[1],ty p.a[1],p.a[1])
  return r
 if k=="typed":
  nonum(e,F(ty a[1]))
  r=site(e,"L",1)
  qc=F r.a[0]
  if qc.k=="":
   fixcell(qc,e.s)
   changed()
  return r
 if k=="comp":
  tgens(a[0],a[1])
  b=ty a[1]
  r=site(e,ismat a[0].a?"X":"L",1)
  _=flow(r.a[0],b,e)
  return r
 if k=="red":
  tgens(a[1],a[2])
  b=F(ty a[2])
  kd=e.s
  if kd=="any" or kd=="all": return I 1
  if kd=="count": return I 62
  if kd=="argmax" or kd=="argmin" or kd=="sort":
   for x in a[1].a: if x.k!="if":
    g=x
    break
   vc=tvar(g.k=="rng"?g.s:g.a[0].a[0].s)
   if kd!="sort": return vc
   r=site(e,"L",1)
   _=flow(r.a[0],vc,e)
   return r
  return redt(e,kd,b)
 if k=="redarr":
  c=F(ty a[1])
  if c.k=="": return none()
  if c.k=="M" or c.k=="L" or c.k=="X": b=F c.a[0]
  else:
   if c.k!="S": bad(e,"{e.s} needs a list, got {show c}")
   b=I 8
  kd=e.s
  if kd=="argmax" or kd=="argmin": return I 32
  if kd=="any" or kd=="all": return I 1
  if kd=="count": return I 62
  return redt(e,kd,b)
 if k=="nary":
  cs=[x in a[1].a: F(ty x)]
  ns=0
  nf=0
  for c in cs:
   if c.k=="": return none()
   ns+=c.k=="S"
   nf+=c.k=="f"
  kd=e.s
  if (kd=="max" or kd=="min") and ns==len cs: return SS()
  for c in cs: nonum(e,c)
  if nf: return FL()
  lo=min(c in cs: c.b)
  hi=max(c in cs: c.b)
  return I(kd=="min" and hi<63?lo:kd=="max" and hi<63?hi:kd=="max" and lo<63?62:63)
 if k=="block":
  tblock a[0].a
  return ty a[1]
 if k=="dim":
  _=ty a[0]
  return I 32
 if k=="slice":
  c=F(ty a[0])
  for x in a[1:]: if x!=nil: nonum(e,F(ty x))
  if c.k!="L" and c.k!="S" and c.k!="": bad(e,"cannot slice {show c}")
  return c
 if k=="fld":
  c=F(ty a[0])
  fn=e.s
  if c.k=="" or c.k=="N":
   cnt=0
   for sn in SNAMES: if fn in FIELDS[sn]:
    cnt+=1
    w=sn
   if cnt!=1: return none()
   _=flow(CUR.ty[a[0].id],cell("R",0,nocells(),w),e)
   return FIELDS[w][fn]
  if c.k!="R": bad(e,"{show c} has no field {fn}")
  if not fn in FIELDS[c.n]: bad(e,"{c.n} has no field {fn}")
  return FIELDS[c.n][fn]
 if k=="idx": return index e
 if k=="call": return builtin(e,e.s,a[1].a)
 bad(e,"expression {k}")
 none()
shrinks()=
 global SHRINKS
 SHRINKS=1
changed()=
 global CHG
 CHG=1
# operators on a struct X call X_add, X_sub, X_mul, X_div, X_mod, X_pow and X_cmp; numbers are converted with X_int
overload(e,o,l,r)=
 x=l.k=="R"?l.n:r.k=="R"?r.n:""
 if x=="" or l.k=="" or l.k=="N" or r.k=="" or r.k=="N": return 0
 cm=o in CMPS
 f=x+"_"+(cm?"cmp":o in OPN?OPN[o]:"None")
 if not f in FIX: return 0
 a=[l.k=="R" or o=="**"?e.a[1]:callN(x+"_int",[e.a[1]],e.ln),r.k=="R" or o=="**"?e.a[2]:callN(x+"_int",[e.a[2]],e.ln)]
 if cm: e.a=[nil,callN(f,a,e.ln),num(0,e.ln)]
 else: turn(e,"call",f,[nil,L a])
 1
# expression in printing position: structs with X_str print through it
shown(x)=
 c=F(ty x)
 c.k=="R" and c.n+"_str" in FIX?callN(c.n+"_str",[x],x.ln):x
redt(e,q,b)=
 if b.k=="": return none()
 if b.k=="S" and (q=="max" or q=="min"): return SS()
 nonum(e,b)
 if b.k=="f": return FL()
 I(q=="max" or q=="min"?b.b:q=="sum" and b.b<=16?62:63)
ismat(gs)=len gs==2 and (gs[0].k=="rng" or gs[0].k=="inf") and (gs[1].k=="rng" or gs[1].k=="inf")
# type of an allocation site, created once per specialisation
site(e,k,n)=
 if not e.id in CUR.site: CUR.site[e.id]=cell(k,0,news n,"")
 F CUR.site[e.id]
index(e)=
 global OPEN
 x=e.a[0]
 ix=e.a[1].a
 if x.k=="idx" and len ix==1 and len x.a[1].a==1: if F(ty x.a[0]).k=="X":
  e.a=[x.a[0],L(x.a[1].a+ix)]
  return index e
 c=F(ty x)
 cs=[i in ix: ty i]
 if c.k=="":
  OPEN=1
  if not GUESS: return none()
  c.k="M"
  c.a=news 2
  changed()
 if c.k=="M":
  if len ix==1: _=flow(c.a[0],cs[0],e)
  else:
   q=F c.a[0]
   if q.k=="":
    q.k="T"
    q.a=news len ix
    changed()
   if q.k!="T" or len q.a!=len ix: bad(e,"map key has a different shape")
   for i,z in cs: _=flow(q.a[i],z,e)
  return c.a[1]
 if c.k=="T":
  n=len c.a
  if not isint ix[0] or ix[0].i<-n or ix[0].i>=n: bad(e,"tuple index must be a constant in range")
  j=ix[0].i
  if j<0: j+=n
  return c.a[j]
 for i in cs: if F(i).k!="i" and F(i).k!="": bad(e,"index must be an integer, got {show i}")
 if c.k=="X":
  if len ix!=2: bad(e,"a matrix needs two indices")
  return c.a[0]
 if c.k=="S": return I 8
 if c.k!="L": bad(e,"cannot index {show c}")
 for _ in ix[1:]:
  c=F c.a[0]
  if c.k=="": return none()
  if c.k=="S": return I 8
  if c.k!="L": bad(e,"too many indices")
 c.a[0]
# checks arguments: one text of allowed kinds per argument, * for anything; are all types known?
want(e,c,ks)=
 if len ks!=len c: bad(e,"{e.s} takes {len ks} arguments")
 r=1
 for i,x in c:
  if x.k!="" and ks[i]!="*" and not x.k in ks[i]: bad(e,"{e.s}: {show x} is not a valid argument")
  if x.k=="": r=0
 r
tlist(e,k,el)=
 r=site(e,k,1)
 _=flow(r.a[0],el,e)
 r
GROW=set "push insert"
builtin(e,f,args)=
 if f in FIX: return tcall(e,f,[x in args: ty x])
 if f in FIELDS:
  fs=FORD[f]
  if len args>len fs: bad(e,"{f} has {len fs} fields")
  for i,x in args: _=flow(FIELDS[f][fs[i]],ty x,x)
  return cell("R",0,nocells(),f)
 c=[x in args: F(ty x)]
 n=len c
 if f=="len":
  _=want(e,c,["LXMS"])
  return I 32
 if f=="sum" or f=="max" or f=="min": bad(e,"{f} is not a method")
 if f=="int":
  if n==2:
   _=want(e,c,["S","i"])
   return I 63
  return want(e,c,["ifS"]) and c[0].k=="i"?I c[0].b:I 63
 if f=="float":
  _=want(e,c,["ifS"])
  return FL()
 if f=="str":
  _=want(e,c,["*"])
  if c[0].k=="R" and c[0].n+"_str" in FIX:
   e.s=c[0].n+"_str"
   return tex e
  return SS()
 if f=="chr":
  _=want(e,c,["i"])
  return SS()
 if f=="floor" or f=="ceil": return want(e,c,["if"])?I 63:none()
 if f=="abs": return want(e,c,["if"])?(c[0].k=="f"?FL():I(min(c[0].b,62))):none()
 if f=="ones":
  _=want(e,c,["i"])
  return I 8
 if f in MATH:
  _=want(e,c,f=="atan2" or f=="pow"?["if","if"]:["if"])
  return FL()
 if f in GROW: if c[0].k=="":
  r=site(e,"L",1)
  _=flow(r.a[0],c[-1],e)
  _=flow(ty args[0],r,e)
  c[0]=F(ty args[0])
 if f=="push":
  if want(e,c,["L","*"]): _=flow(c[0].a[0],c[1],e)
  return VV()
 if f=="pop":
  shrinks()
  _=want(e,c,n==2?["L","i"]:["L"])
  return c[0].k=="L"?c[0].a[0]:none()
 if f=="insert":
  if want(e,c,["L","i","*"]): _=flow(c[0].a[0],c[2],e)
  return VV()
 if f=="del":
  if want(e,c,["M","*"]): _=flow(c[0].a[0],c[1],e)
  return VV()
 if f=="clear":
  shrinks()
  _=want(e,c,["LM"])
  return VV()
 if f=="resize":
  shrinks()
  _=want(e,c,["L","i"])
  return VV()
 if f=="split":
  _=want(e,c,n==1?["S"]:["S","S"])
  return tlist(e,"L",SS())
 if f=="join":
  _=want(e,c,["L","S"])
  return SS()
 if f=="find":
  _=want(e,c,n==2?["S","S"]:["S","S","i"])
  return I 63
 if f=="replace":
  _=want(e,c,["S","S","S"])
  return SS()
 if f=="upper" or f=="lower" or f=="trim":
  _=want(e,c,["S"])
  return SS()
 if f=="starts" or f=="ends":
  _=want(e,c,["S","S"])
  return I 1
 if f=="sort" or f=="rev" or f=="copy":
  if not want(e,c,[f=="rev"?"LS":f=="copy"?"LM":"L"]): return none()
  if c[0].k=="S": return SS()
  r=site(e,c[0].k,len c[0].a)
  for i,x in r.a: _=unify(x,c[0].a[i],e)
  return r
 if f=="keys" or f=="vals": return want(e,c,["M"])?tlist(e,"L",c[0].a[f=="vals"]):none()
 if f=="swap":
  _=want(e,c,["L","i","i"])
  return VV()
 if f=="get":
  if not want(e,c,["M","*","*"]): return none()
  _=flow(c[0].a[0],c[1],e)
  _=flow(c[0].a[1],c[2],e)
  return c[0].a[1]
 if f=="put": return VV()
 if f=="read":
  _=want(e,c,["S"])
  return SS()
 if f=="write":
  _=want(e,c,["S","S"])
  return VV()
 if f=="exit":
  _=want(e,c,["i"])
  return VV()
 if f=="flush":
  _=want(e,c,[""][:0])
  return VV()
 if f=="run":
  _=want(e,c,["L"])
  if c[0].k=="L": _=flow(c[0].a[0],SS(),e)
  return I 63
 if f=="env" or f=="warn":
  _=want(e,c,["S"])
  return f=="env"?SS():VV()
 if f=="has" or f=="drop":
  _=want(e,c,["S"])
  return I 1
 if f=="exepath":
  _=want(e,c,[""][:0])
  return SS()
 if f=="bytes":
  _=want(e,c,["L"])
  return SS()
 if f=="bits":
  _=want(e,c,["f"])
  return I 63
 if f=="mulhi":
  _=want(e,c,["i","i"])
  return I 63
 bad(e,"unknown function {f}")
 none()
