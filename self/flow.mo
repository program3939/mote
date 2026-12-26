# code generation: regions, statements, loops, proofs that an index is in range
use gen
struct Fr p i nx en st hi dn md b
struct Es sm k p h nx en n i q
struct Lm m c ln e
struct Fo m c e
struct Fd a d m os
struct Ns ok rows
# body of a loop nest or quantifier, run by runk() in the innermost loop
struct Kt k b e r s p h t ec w d m ix on z T ct g
hasref(c)=
 c=F c
 if c.k in REFS or c.k=="S": return 1
 if c.k=="T": for x in c.a: if hasref x: return 1
 0
assigned(x)=
 r={"":1}
 del(r,"")
 for n in walk x: for q in tv n: r[q.s]=1
 r
# is variable n born in every iteration of this loop body and unused elsewhere?  body nil: the whole function
localto(n,b)=
 if n in SHARED and not "." in n: return 0
 if b==nil: return 1
 k=0
 for q in walk b: k+=q.k=="var" and q.s==n
 k>=NAMES[n] and born(n,b)
# region of a loop: opened by gnest() once the first generator's operands are evaluated
enter(n,b)=
 h=Hh(n,b,nil)
 if not wantregion(GI,n): h=nil
 h
glrt(n)=
 DECL["@"+n]="@{n} = external global i64"
# The outermost loop of ordinary code gets its region at once.  Everywhere else the region is opened only after an iteration
# really allocated something: loops that rarely allocate cost one comparison, and the first iteration's garbage falls to the enclosing region
openr(h)=
 lazy=len REGS or GI.hot
 m=slot "[12 x i64]"
 mk=slot "i64"
 glrt "rt_rm"
 o=""
 h0=""
 if lazy:
  glrt "hp"
  o=slot "i1"
  h0=slot "i64"
  em "store i1 false, ptr {o}"
  em "store i64 0, ptr {mk}"
  em("store i64 {op "load i64, ptr @hp"}, ptr {h0}")
 r=Rg(m,mk,h.body,o,h0)
 REGS.push(r)
 h.r=r
 if not lazy: doenter r
# region of a whole function call: only once the surrounding region holds a fair amount of memory, so that small functions stay cheap
openfn(h)=
 m=slot "[12 x i64]"
 mk=slot "i64"
 o=slot "i1"
 glrt "rt_rm"
 glrt "hp"
 glrt "rt_fr"
 em "store i1 false, ptr {o}"
 em "store i64 0, ptr {mk}"
 r=Rg(m,mk,h.body,o,"")
 REGS.push(r)
 h.r=r
 A=lab()
 B=lab()
 u=op("sub i64 {op "load i64, ptr @hp"}, {op "load i64, ptr @rt_rm"}")
 br(op("icmp uge i64 {u}, {op "load i64, ptr @rt_fr"}"),A,B)
 lbl A
 doenter r
 jmp B
 lbl B
around(r)=
 x=REGS[:0]
 for q in REGS:
  if q==r: return [y in x,y.op!="": y]
  x.push(q)
 REGS[:0]
# variables that outlive an enclosing region which is not open yet are pinned against this one
doenter(r)=
 cv("rt_enter",["ptr {r.m}"])
 rm=op "load i64, ptr @rt_rm"
 em "store i64 {rm}, ptr {r.mk}"
 if r.op!="": em "store i1 true, ptr {r.op}"
 for q in around r: remark(q,rm)
remark(q,z)=
 a=op("load i1, ptr {q.op}")
 b=op("load i64, ptr {q.mk}")
 em("store i64 {op("select i1 {a}, i64 {b}, i64 {z}")}, ptr {q.mk}")
# evacuate the survivors of a region: variables that may still refer to memory of the iteration
collect(b,ret)=
 global GCOL
 cv("rt_cbegin",nos())
 ps=nos()
 cs=nocells()
 if b!=nil:
  rs=[n in sort keys assigned b,(islocal n and not (n in SHARED and not "." in n) and hasref vcell n and not localto(n,b)): n]
  for n in rs: if n in GI.vars: ps.push(varp n)
  for n in rs: cs.push(vcell n)
 gs=nos()
 for n in sort keys SHARED: if n in MAIN.vars: if hasref MAIN.vars[n]: gs.push(n)
 if len gs<=4: for n in gs:
  ps.push("@g."+n)
  cs.push(F MAIN.vars[n])
 moveall(ps,cs)
 r=""
 if ret!=nil: r=move(ret.r,ret.t)
 if len gs>4:
  GCOL=gs
  em "call {oCC} void @gl.collect()"
 else: cv("rt_cend",nos())
 viewall(ps,cs)
 r
GCOL=nos()
moveall(ps,cs)=
 for j,p in ps:
  c=cs[j]
  em("store {lt c} {move(op("load {lt c}, ptr {p}"),c)}, ptr {p}")
viewall(ps,cs)=
 for j,p in ps: if stable(cs[j],p): keepview(p,op("load i32, ptr {p}"),cs[j])
# with many global variables their part of every collection, and its end, is one function
collectall()=
 global GI,TN,VO,ALIVE,OUT
 GI=MAIN
 TN=0
 VO={}
 ALIVE={}
 OUT=nos()
 ps=[n in GCOL: "@g."+n]
 cs=[n in GCOL: F MAIN.vars[n]]
 moveall(ps,cs)
 cv("rt_cend",nos())
 viewall(ps,cs)
 FUNS.push("define internal {oCC} void @gl.collect() noinline #1 \{\n"+OUT.join("\n")+"\n  ret void\n\}")
move(r,c)=
 c=F c
 if c.k=="T":
  for j,x in c.a: if hasref x: r=op("insertvalue {lt c} {r}, {lt x} {move(op("extractvalue {lt c} {r}, {j}"),x)}, {j}")
  return r
 if c.k=="S": return call("i64","rt_croot",["i64 {r}","i32 1"])
 c.k in REFS?op("trunc i64 {call("i64","rt_croot",["i64 {op("zext i32 {r} to i64")}","i32 {tid c}"])} to i32"):r
leave(r,del_)=
 global REGS
 if r==nil: return
 B=""
 if r.op!="":
  A=lab()
  B=lab()
  br(op("load i1, ptr {r.op}"),A,B)
  lbl A
 cv("rt_leave",["ptr {r.m}"])
 for q in around r: remark(q,"0")
 if r.op!="":
  jmp B
  lbl B
 if del_: REGS=[q in REGS,q!=r: q]
leaveh(h)=
 if h!=nil: leave(h.r,1)
# end of an iteration
reset(h)=
 if h==nil: return
 r=h.r
 A=lab()
 B=lab()
 if r.op!="":
  l=lab()
  O=lab()
  X=lab()
  br(op("load i1, ptr {r.op}"),X,l)
  lbl l
  z=op "load i64, ptr @hp"
  br(op("icmp eq i64 {z}, {op("load i64, ptr {r.h0}")}"),B,O)
  lbl O
  doenter r
  jmp B
  lbl X
 unlikely(call("i1","rt_iter",nos()),A,B)
 lbl A
 _=collect(r.body,nil)
 jmp B
 lbl B
# value about to be stored in variable n: note when it comes from a region that n outlives
outlive(v,c,n)=
 c=F c
 if not HASREG or v.c or not hasref c: return v
 if n in SHARED and not "." in n: return survive(v,c,"")
 for r in REGS: if not localto(n,r.body): return survive(v,c,r.mk)
 v
limv(l)=l==""?"0":op("add i64 {op("load i64, ptr {l}")}, -8")
survive(v,c,l)=
 c=F c
 if c.k=="T":
  r=conv(v,c)
  for j,x in c.a: if hasref x:
   q=survive(val(op("extractvalue {lt c} {r}, {j}"),x),x,l)
   r=op("insertvalue {lt c} {r}, {lt x} {q.r}, {j}")
  return mv("T",r,c)
 if c.k=="S":
  if WINDOW: v=mv("S",call("i64","rt_own",["i64 {v.r}"]),c)
  cv("rt_pinat",["i64 "+op("and i64 {v.r}, 34359738367"),"i64 "+limv l])
 elif v.r!="0": cv("rt_pinat",["i64 "+op("shl i64 {op("zext i32 {v.r} to i64")}, 3"),"i64 "+limv l])
 v
# value stored in a brand new object: only strings inside the input window need a copy
owned(v,c)=
 c=F c
 if not WINDOW or v.c: return v
 if c.k=="S": return mv("S",call("i64","rt_own",["i64 {v.r}"]),c)
 if c.k=="T" and v.k=="T":
  r=conv(v,c)
  for j,x in c.a: if F(x).k=="S" or F(x).k=="T":
   q=owned(val(op("extractvalue {lt c} {r}, {j}"),x),x)
   r=op("insertvalue {lt c} {r}, {lt x} {q.r}, {j}")
  return mv("T",r,c)
 v
# value v of type c is stored inside object h of type oc
into(h,v,c,oc)=
 c=F c
 if not HASREG or v.c: return v
 if c.k=="S": return mv("S",call("i64","rt_kin",["i32 {h}","i64 {v.r}","i32 {tid oc}"]),c)
 if c.k=="T":
  r=conv(v,c)
  for j,x in c.a: if hasref x:
   q=into(h,val(op("extractvalue {lt c} {r}, {j}"),x),x,oc)
   r=op("insertvalue {lt c} {r}, {lt x} {q.r}, {j}")
  return mv("T",r,c)
 if c.k in REFS and v.r!="0": cv("rt_pinin",["i32 {h}","i32 {v.r}","i32 {tid oc}"])
 v
# --- statements
blockl(b)=
 for x in b: stm x
setvar(n,v)=
 c=vcell n
 if c.k=="V": fail("{vname n} has no value")
 if n in BIND: del(BIND,n)
 if (c.k=="L" or c.k=="X" or c.k=="M") and v.k=="h" and v.r in ALIVE: valid v.r
 v=outlive(v,c,n)
 p=varp n
 r=conv(v,c)
 em("store {lt c} {r}, ptr {p}{gtag p}")
 keepview(p,r,c)
# tell LLVM that this object exists: reading its header may be moved in front of loops
valid(h)=
 if oSM: return
 if not "llvm.assume" in DECL: DECL["llvm.assume"]="declare void @llvm.assume(i1)"
 p=addr(h,0)
 em "call void @llvm.assume(i1 true) [ \"dereferenceable\"(ptr {p}, i64 16), \"align\"(ptr {p}, i64 8) ]"
getvar(n)=
 if n in BIND: return BIND[n]
 k=vk(GI,n)
 if k in CONST: return ci CONST[k]
 if k in CSTR: return cstr(CSTR[k])
 c=vcell n
 p=varp n
 g=gtag p
 v=val(op("load {lt c}, ptr {p}{g}"),c)
 if v.k=="h" and stable(c,n):
  z=["","","",""]
  for f in hf c: z[f]=op("load i32, ptr {vslot(p,f)}{g}")
  VO[v.r]=z
 v
cstr(s)=V("S",lit s,SS(),3,0,0.,s)
# packed constant string
lit(b)=
 global NSTR
 if b=="": return "0"
 if not b in STRS:
  n="@s.{NSTR}"
  NSTR+=1
  STRS[b]=n
  GLOB.push("{n} = private unnamed_addr constant [{len b} x i8] c\""+[c in b: "\\{c:02X}"].join("")+"\", align 1")
 "add (i64 ptrtoint (ptr {STRS[b]} to i64), i64 {len b<<35})"
assign(t,v,st)=
 if t.k=="var":
  setvar(t.s,v)
  return
 if t.k=="tup":
  if v.k=="T":
   for j,x in t.a[0].a: assign(x,val(op("extractvalue {lt v.t} {v.r}, {j}"),F(v.t).a[j]),st)
   return
  c=F v.t
  guard(op("icmp uge i64 {hlen v.r}, {len t.a[0].a}"),st,0)
  d=hdr(v.r,0)
  z=stz c.a[0]
  for j,x in t.a[0].a: assign(x,loadp(addr(d,j*z),c.a[0]),st)
  return
 h,p,c=place t
 v=into(h,v,c,owner t)
 storeto(t,p,v,c)
ismap(t)=t.k=="idx" and gty(t.a[0]).k=="M"
storeto(t,p,v,c)=
 if ismap t: storev(p,v,c,0)
 elif t.k=="fld": storef(p,v,c,t)
 else: storep(p,v,c)
# type of the object that directly contains place t
owner(t)=
 c=gty t.a[0]
 if t.k=="idx" and c.k=="L": for _ in t.a[1].a[1:]: c=F c.a[0]
 c
# object, address, type of an assignable place
place(t)=
 if t.k=="fld":
  b=ex(t.a[0])
  n=F(b.t).n
  d=layout n
  p=addr(b.r,d[t.s])
  return b.r,p,FIELDS[n][t.s]
 c=gty t.a[0]
 if c.k=="M":
  h=grown(t.a[0])
  k,kd,es=gkey(c,t.a[1].a)
  a=call("i64","rt_mref",["i32 {h.r}","i64 {k}","i64 {kd}","i64 {es}"])
  p=op("getelementptr i8, ptr @H, i64 {a}")
  return h.r,p,c.a[1]
 if c.k=="T": bad(t,"tuples cannot be modified")
 gelem(t)
ftag(e)=tag("{gty(e.a[0]).n}.{e.s}")
loadf(p,c,e)=
 c=F c
 r=op("load {stt c}, ptr {p}, align {c.k=="T"?4:stz c}{ftag e}")
 x=stx c
 val(x!=""?op("{x} {stt c} {r} to {lt c}"):r,c)
storef(p,v,c,e)=
 r=narrow(conv(v,c),c)
 em("store {stt c} {r}, ptr {p}, align {F(c).k=="T"?4:stz c}{ftag e}")
kwords(c)=F(c).k=="S"?3:words c
koff(c)=F(c).k=="S"?2:0
words(c)=
 c=F c
 if c.k!="T": return 1
 r=0
 for x in c.a: r+=words x
 r
# map values: one 8 byte word per component
storev(p,v,c,off)=
 c=F c
 if c.k=="T":
  r=conv(v,c)
  for j,x in c.a:
   storev(p,val(op("extractvalue {lt c} {r}, {j}"),x),x,off)
   off+=words x
  return
 q=off?op("getelementptr i64, ptr {p}, i64 {off}"):p
 r=conv(v,c)
 t=lt c
 if t=="i32":
  r=op("zext i32 {r} to i64")
  t="i64"
 em("store {t} {r}, ptr {q}, align 8{tag "map"}")
loadv(p,c,off)=
 c=F c
 if c.k=="T":
  r="undef"
  for j,x in c.a:
   r=op("insertvalue {lt c} {r}, {lt x} {loadv(p,x,off).r}, {j}")
   off+=words x
  return mv("T",r,c)
 q=off?op("getelementptr i64, ptr {p}, i64 {off}"):p
 t=lt c
 if t=="i32": return val(op("trunc i64 {op("load i64, ptr {q}, align 8{tag "map"}")} to i32"),c)
 val(op("load {t}, ptr {q}, align 8{tag "map"}"),c)
# key word or address, kind, words per entry for a map access
gkey(c,ix)=
 kc=F c.a[0]
 vs_=[i in ix: ex(i)]
 es=words c.a[1]
 if kc.k=="T":
  n=len kc.a
  for x in kc.a: if F(x).k=="S" or F(x).k=="T" or F(x).k=="f": bad(ix[0],"map keys can be numbers, strings, objects or tuples of whole numbers")
  if len vs_==1:
   o=vs_[0]
   vs_=[j<n: val(op("extractvalue {lt o.t} {o.r}, {j}"),F(o.t).a[j])]
  p=slot "[{n} x i64]"
  for j,v in vs_:
   r=conv(v,I 63)
   em("store i64 {r}, ptr {op("getelementptr i64, ptr {p}, i64 {j}")}")
  z=op("ptrtoint ptr {p} to i64")
  return z,n+1,n+es
 v=vs_[0]
 z=kc.k=="f"?op("bitcast double {conv(v,kc)} to i64"):conv(v,I 63)
 z,int(kc.k=="S"),kwords kc+es
stm(x)=
 global BIND
 k=x.k
 a=x.a
 if k=="set":
  tg=a[0].a
  es=a[1].a
  if len tg==1 and isdir tg[0]:
   dirfill(tg[0].s,es[0])
   return
  if len es==1 and es[0].rec!="": if lastonly(es[0]): return
  if len tg>1 and len es==1:
   assign(nd("tup","",[a[0]],x.ln),ex(es[0]),x)
   return
  vs_=[e in es: ex(e)]
  for j,t in tg: assign(t,vs_[j],x)
 elif k=="aug": gaug x
 elif k=="expr": shw(a[0].a,1)
 elif k=="if":
  c=ex(a[0])
  if c.c:
   blockl(ctrue c?a[1].a:a[2].a)
   return
  A=lab()
  B=lab()
  E=lab()
  br(b1 c,A,len a[2].a?B:E)
  lbl A
  sb=copy BIND
  blockl a[1].a
  jmp E
  merge sb
  if len a[2].a:
   lbl B
   blockl a[2].a
   jmp E
   merge sb
  lbl E
 elif k=="while":
  H=lab()
  B=lab()
  X=lab()
  E=lab()
  unbind a[1]
  r=enter(x,a[1])
  if r!=nil: openr r
  jmp H
  lbl H
  br(b1 ex(a[0]),B,E)
  lbl B
  LOOPS.push(Lp(X,E,r,len REGS))
  sb=copy BIND
  blockl a[1].a
  merge sb
  _=pop LOOPS
  jmp X
  lbl X
  reset r
  jmp H
  lbl E
  leaveh r
 elif k=="for":
  if not wantregion(GI,x): if unrolled(a[0].a,a[1]): return
  unbind a[1]
  E=lab()
  r=enter(x,a[1])
  K=kt("for",a[1],x)
  K.r=r
  K.s=E
  gnest(a[0].a,K,a[1],r,1)
  jmp E
  lbl E
  leaveh r
 elif k=="break" or k=="continue":
  if len LOOPS==0: bad(x,"{k} outside a loop")
  o=last LOOPS
  for q in rev REGS[o.n:]: leave(q,0)
  jmp(k=="break"?o.en:o.nx)
  dead()
 elif k=="return":
  c=F GI.ret
  v=VOID()
  if a[0]!=nil: v=ex(a[0])
  has_=c.k!="V" and c.k!=""
  z=has_?conv(v,c):""
  for q in REGS: if q!=FREG:
   leave(q,0)
   break
  if FREG!=nil:
   if has_ and hasref c: z=finish mv("",z,c)
   else: _=finish nil
  em(has_?"ret {lt c} {z}":"ret void")
  dead()
 else: bad(x,k)
kt(k,b,e)=Kt(k,b,e,nil,"","","",nil,nil,"","","",nos(),0,noi(),"",nil,nil)
# end of a function region: drop its garbage, keep the result
finish(ret)=
 O=lab()
 X=lab()
 o=FREG.op
 p=""
 if ret!=nil:
  p=slot lt ret.t
  em("store {lt ret.t} {ret.r}, ptr {p}")
 br(op("load i1, ptr {o}"),O,X)
 lbl O
 A=lab()
 B=lab()
 unlikely(call("i1",ret==nil?"rt_iter":"rt_big",nos()),A,B)
 lbl A
 z=collect(nil,ret)
 if ret!=nil: em("store {lt ret.t} {z}, ptr {p}")
 jmp B
 lbl B
 leave(FREG,0)
 jmp X
 lbl X
 ret==nil?"":op("load {lt ret.t}, ptr {p}")
nev(e,cur)=
 if e.k=="var" and e.s in cur: return cur[e.s]
 if e.k=="dim" and isdir e.a[0]: return DIR[vk(GI,e.a[0].s)].z[e.i]
 if e.k=="bin" and (e.s=="+" or e.s=="-"):
  x=nev(e.a[1],cur)
  y=nev(e.a[2],cur)
  return x==NO or y==NO?NO:e.s=="+"?x+y:x-y
 if e.k=="var" and e.s in BIND: if BIND[e.s].c: return BIND[e.s].c==1?BIND[e.s].ci:NO
 ceval(GI,e)
# all index tuples of a loop nest with constant bounds; not ok if there are too many or they are unknown
nest(gs,cur,limit)=
 bad_=Ns(0,[noi()][:0])
 if not len gs: return Ns(1,[noi()])
 g=gs[0]
 if g.k!="rng": return bad_
 lo=nev(g.a[1],cur)
 hi=nev(g.a[2],cur)
 st=1
 if g.a[3]!=nil: st=nev(g.a[3],cur)
 if lo==NO or hi==NO or st==NO or st==0: return bad_
 if g.i: hi+=st>0?1:-1
 n=st>0?(hi-lo+st-1)//st:(lo-hi-st-1)//(-st)
 if n>limit: return bad_
 r=[noi()][:0]
 for j<max(n,0):
  c=copy cur
  c[g.s]=lo+j*st
  q=nest(gs[1:],c,limit)
  if not q.ok or len r+len q.rows>limit: return bad_
  for y in q.rows: r.push([lo+j*st]+y)
 Ns(1,r)
nocur()=
 r={"":0}
 del(r,"")
 r
# loops with few constant iterations are written out; indices become constants and checks disappear
unrolled(gs,b)=
 global BIND
 if oSM or NOKERN: return 0
 it=nest(gs,nocur(),32)
 if not it.ok: return 0
 w=walk b
 if len it.rows*len w>1500: return 0
 asg=assigned b
 names=nos()
 for g in gs: if g.k=="rng":
  names.push(g.s)
  if g.s in asg: return 0
 for n in w: if n.k=="break" or n.k=="continue" or n.k=="while" or n.k=="return" or (n.k=="for" or n.k=="comp" or n.k=="red") and not nested(n,names): return 0
 unbind b
 for ix in it.rows:
  sb=copy BIND
  for j,v in ix: BIND[gs[j].s]=ci v
  blockl b.a
  for g in gs: if g.s in BIND: del(BIND,g.s)
  merge sb
 1
# inner loop with constant bounds, given that the outer indices are constants
nested(n,names)=
 global BIND
 sb=BIND
 BIND=copy sb
 for k in names: BIND[k]=ci 1
 r=nest((n.k=="red"?n.a[1]:n.a[0]).a,nocur(),32).ok
 BIND=sb
 r
merge(sb)=
 global BIND
 z=copy sb
 for k in keys sb: if not k in BIND: del(z,k)
 BIND=z
unbind(b)=
 for n in walk b: for q in tv n: if q.s in BIND:
  v=BIND[q.s]
  del(BIND,q.s)
  c=vcell q.s
  r=conv(v,c)
  em("store {lt c} {r}, ptr {varp q.s}")
gaug(x)=
 t=x.a[0]
 e=x.a[2]
 o=x.s
 c=gty t
 if o=="push":
  v=ex(e)
  gpush(grown(t).r,v,c)
  return
 if o=="extend":
  b=ex(e)
  a=grown(t)
  cv("rt_extend",["i32 {a.r}","i32 {b.r}","i64 {stz c.a[0]}"])
  if HASREG and hasref c.a[0]: cv("rt_pinlist",["i32 {a.r}","i32 {tid c}"])
  return
 if t.k=="var":
  v=ex(e)
  if c.k=="S" and o=="+": setvar(t.s,vs(call("i64","rt_app",["i64 {getvar(t.s).r}","i64 {v.r}"])))
  else: setvar(t.s,ari(o,getvar t.s,v,t,e,x,""))
  return
 v=ex(e)
 h,p,c2=place t
 if ismap t: old=loadv(p,c2,0)
 elif t.k=="fld": old=loadf(p,c2,t)
 else: old=loadp(p,c2)
 r=into(h,ari(o,old,v,t,e,x,""),c2,owner t)
 storeto(t,p,r,c2)
gpush(h,v,c)=
 ec=F(F(c).a[0])
 z=stz ec
 v=into(h,v,ec,c)
 n=hdr(h,1)
 G=lab()
 P_=lab()
 full=op("icmp eq i32 {n}, {hdr(h,2)}")
 unlikely(full,G,P_)
 lbl G
 cv("rt_grow",["i32 {h}","i64 {op("zext i32 {op("add i32 {n}, 1")} to i64")}","i64 {z}"])
 jmp P_
 lbl P_
 d=hdr(h,0)
 storep(gat(d,op("zext i32 {n} to i64"),ec),v,ec)
 m=op("add i32 {n}, 1")
 em("store i32 {m}, ptr {addr(h,4)}, align 4{tag "hdr"}")
gat(d,i,c)=op("getelementptr {stt c}, ptr {addr(d,0)}, i64 {i}")
# --- loops
# counted loop over i64 operands; the body is emitted between frb and fre
frb(lo,hi,st,dn)=
 p=slot "i64"
 B=lab()
 X=lab()
 E=lab()
 em "store i64 {lo}, ptr {p}"
 md=""
 if NOKERN or COLD>0: md=coldloop()
 br(op("icmp {dn?"sgt":"slt"} i64 {lo}, {hi}"),B,E)
 lbl B
 Fr(p,op("load i64, ptr {p}"),X,E,st,hi,dn,md,B)
fre(f)=
 jmp f.nx
 lbl f.nx
 j=op("add nsw i64 {op("load i64, ptr {f.p}")}, {f.st}")
 em "store i64 {j}, ptr {f.p}"
 brm(op("icmp {f.dn?"sgt":"slt"} i64 {j}, {f.hi}"),f.b,f.en,f.md)
 lbl f.en
# loops of a fallback path: small code, no vectors
coldloop()=
 a=len MD
 MD.push("!{a} = distinct !\{!{a}, !{a+1}, !{a+2}\}")
 MD.push("!{a+1} = !\{!\"llvm.loop.unroll.disable\"\}")
 MD.push("!{a+2} = !\{!\"llvm.loop.vectorize.enable\", i1 false\}")
 ", !llvm.loop !{a}"
bound(e,inc)=
 v=ex(e)
 r=v.k=="f"?fpi(inc?"floor":"ceil",v.r):i64 v
 inc?op("add nsw i64 {r}, 1"):r
sat(r)=
 if not "fptosi" in DECL: DECL["fptosi"]="declare i64 @llvm.fptosi.sat.i64.f64(double)"
 op("call i64 @llvm.fptosi.sat.i64.f64(double {r})")
fpi(f,r)=sat(call("double","llvm.{f}.f64",["double {r}"]))
work(e)=
 if e.k=="comp" or e.k=="red" or e.k=="for":
  gs=(e.k=="red"?e.a[1]:e.a[0]).a
  b=e.k=="red"?e.a[2]:e.a[1]
  n=1
  for j,x in gs: if x.k!="if":
   lo=NO
   hi=NO
   if x.k=="rng":
    lo=ceval(GI,x.a[1])
    hi=ceval(GI,x.a[2])
   elif x.k=="each" and isdir x.a[1]:
    lo=1
    hi=DIR[vk(GI,x.a[1].s)].z[0]
   n=satmul(n,lo!=NO and hi!=NO?max(hi-lo+1,1):j?1<<10:1<<16)
  return satmul(n,work b)
 w=e.k=="while" or e.k=="call" and e.id in GI.calls?32:1
 for x in walk L e.a:
  if x==e: continue
  if x.k=="comp" or x.k=="red" or x.k=="for": w=max(w,work x)
  elif x.k=="while" or x.k=="call" and x.id in GI.calls: w=max(w,32)
 w
satmul(a,b)=a>(1<<40)//b?1<<40:a*b
# loop nest; a nest that runs once and is over in microseconds gets compact code
gnest(gs,K,b,rg,first)=
 global COLD
 if first and COLD<0:
  COLD=not len LOOPS and not GI.hot and work(nd("for","",[L gs,b],0))<1<<15
  nestgens(gs,K,b,rg,first)
  COLD=-1
 else: nestgens(gs,K,b,rg,first)
inner(K,rest,b,nx)=
 global CONT
 s=CONT
 CONT=nx
 gnest(rest,K,b,nil,0)
 CONT=s
putv(n,v,asg)=
 c=vcell n
 if n in asg:
  r=conv(v,c)
  p=varp n
  em("store {lt c} {r}, ptr {p}")
  keepview(varp n,r,c)
 else:
  BIND[n]=v
  if v.k=="h" and stable(c,""): VO[v.r]=look(v.r,c)
# loop nest; the body K runs in the innermost loop.  K.ix collects zero based positions (for matrices)
nestgens(gs,K,b,rg,first)=
 global BIND,SAFE,LB
 if not len gs:
  runk(K,CONT)
  return
 g=gs[0]
 rest=gs[1:]
 if g.k=="if":
  if rg!=nil and first: bad(g,"start with a generator")
  A=lab()
  B=lab()
  br(b1 ex(g.a[0]),A,B)
  lbl A
  sb=copy BIND
  gnest(rest,K,b,nil,0)
  jmp B
  lbl B
  merge sb
  return
 sb=copy BIND
 sf=copy SAFE
 lb=L [L rest,b]
 asg=assigned lb
 rr=nil
 if first: rr=rg
 if g.k=="rng":
  n=g.s
  st=g.a[3]
  dn=0
  if st!=nil: dn=st.k=="num" and (st.s=="f"?st.f<0.:st.i<0)
  l=i64 ex(g.a[1])
  if dn:
   h=ex(g.a[2])
   H=h.k=="f"?fpi("floor",h.r):i64 h
   if g.i: H=op("sub nsw i64 {H}, 1")
  else: H=bound(g.a[2],g.i)
  t="1"
  if st!=nil: t=i64 ex(st)
  if st!=nil and not dn and st.k!="num": guard(op("icmp sgt i64 {t}, 0"),g,3)
  if rr!=nil: openr rr
  lim=[Lm(0,0,"",g)][:0]
  if not n in asg and not dn: lim=presafe(n,g,l,H,rest,b,asg)
  H2=H
  for q in lim:                              # first i with m*i+c >= ln
   d=q.m-1-q.c
   x=d?op("add i64 {q.ln}, {d}"):q.ln
   H2=call("i64","llvm.smin.i64",["i64 {H2}","i64 {q.m>1?op("sdiv i64 {x}, {q.m}"):x}"])
  so=Ns(0,[noi()][:0])
  ks=SAFE[:0]
  sc=""
  if not n in asg and not dn and rg==nil: sc=soften(n,l,H,rest,b,asg,ks)
  if sc!="":                                 # accesses behind conditions: if all of them fit, a loop without any checks
   A=lab()
   B=lab()
   E=lab()
   br(sc,A,B)
   lbl A
   keep=copy SAFE
   for q in ks: SAFE.push(q)
   rloop(g,l,H,H2,t,dn,lim,rest,K,b,rr,asg)
   SAFE=keep
   jmp E
   lbl B
   rloop(g,l,H,H2,t,dn,lim,rest,K,b,rr,asg)
   jmp E
   lbl E
  else: rloop(g,l,H,H2,t,dn,lim,rest,K,b,rr,asg)
 else:
  o=LB
  LB=lb
  geach(g,rest,K,b,rr,asg)
  LB=o
 for k in keys asg: if k in sb: del(sb,k)
 BIND=sb
 SAFE=sf
# start and end of a loop body whose region is reset after every round
rin(rr,nx)=rr==nil?nx:lab()
rout(rr,l)=
 if rr!=nil:
  jmp l
  lbl l
  reset rr
rloop(g,l,H,H2,t,dn,lim,rest,K,b,rr,asg)=
 n=g.s
 f=frb(l,H2,t,dn)
 x=rin(rr,f.nx)
 putv(n,mv("i",f.i,vcell n),asg)
 if K.on: K.ix.push(l=="0" and t=="1"?f.i:op("sdiv i64 {op("sub i64 {f.i}, {l}")}, {t}"))
 inner(K,rest,b,x)
 if K.on: _=pop K.ix
 rout(rr,x)
 fre f
 if not len lim: return
 i=op("load i64, ptr {f.p}")
 en=op("icmp sge i64 {i}, {H}")               # ended before its real end: the next index is the invalid one
 for q in lim:
  y=q.m>1?op("mul i64 {i}, {q.m}"):i
  z=op("add i64 {y}, {q.c}")
  guard(op("or i1 {en}, {op("icmp slt i64 {z}, {q.ln}")}"),q.e,0)
geach(g,rest,K,b,rr,asg)=
 ns=[y in g.a[0].a: y.s]
 x=g.a[1]
 c=gty x
 two=len ns==2
 z=last ns
 inp=x.k=="var" and not gvar(GI,x.s)
 if inp and (x.s=="lines" or x.s=="words" or x.s=="ints"):          # streaming input
  cnt=""
  if two:
   cnt=slot "i64"
   em "store i64 0, ptr {cnt}"
  p=slot "i64"
  if rr!=nil: openr rr
  H=lab()
  B=lab()
  X=lab()
  E=lab()
  jmp H
  lbl H
  if x.s=="ints": br(call("i1","rt_nextint",["ptr {p}","i64 {g.ln}"]),B,E)
  else: br(call("i1","rt_token",["i32 {int(x.s=="lines")}","i1 {rr!=nil?"false":"true"}","ptr {p}"]),B,E)
  lbl B
  l=rin(rr,X)
  w=op("load i64, ptr {p}")
  putv(z,x.s=="ints"?vi w:vs w,asg)
  if two:
   i=op("load i64, ptr {cnt}")
   em("store i64 {op("add nuw nsw i64 {i}, 1")}, ptr {cnt}")
   putv(ns[0],vib(i,32),asg)
  inner(K,rest,b,l)
  rout(rr,l)
  jmp X
  lbl X
  jmp H
  lbl E
  return
 if isdir x:
  k=vk(GI,x.s)
  if rr!=nil: openr rr
  p=dirptr k
  f=frb("0",str dcount DIR[k],"1",0)
  l=rin(rr,f.nx)
  if two: putv(ns[0],vib(f.i,32),asg)
  putv(z,loadp(dirat(k,f.i,p),DIR[k].ec),asg)
  inner(K,rest,b,l)
  rout(rr,l)
  fre f
  return
 if x.k=="lit" and c.k=="L" and len x.a[0].a>0 and len x.a[0].a<=32 and not oSM:
  ec=F c.a[0]
  vs_=[q in x.a[0].a: ex(q)]
  t=stt ec
  p=slot "[{len vs_} x {t}]"
  if rr!=nil: openr rr
  for j,q in vs_:
   a=op("getelementptr {t}, ptr {p}, i64 {j}")
   storep(a,owned(q,ec),ec)
  f=frb("0",str len vs_,"1",0)
  l=rin(rr,f.nx)
  putel(ns,loadp(op("getelementptr {t}, ptr {p}, i64 {f.i}"),ec),ec,f.i,asg)
  inner(K,rest,b,l)
  rout(rr,l)
  fre f
  return
 v=ex(x)
 if rr!=nil: openr rr
 if c.k=="S":
  n=op("lshr i64 {v.r}, 35")
  d=op("getelementptr i8, ptr @H, i64 {op("and i64 {v.r}, 34359738367")}")
  f=frb("0",n,"1",0)
  l=rin(rr,f.nx)
  if two: putv(ns[0],vib(f.i,32),asg)
  a=op("getelementptr i8, ptr {d}, i64 {f.i}")
  putv(z,vib(op("zext i8 {op("load i8, ptr {a}{tag "chr"}")} to i64"),8),asg)
  inner(K,rest,b,l)
  rout(rr,l)
  fre f
  return
 if c.k=="M":
  bits_=not oSM and not remaps(GI,LB,c,nocur())
  p=""
  if bits_: H,X,E,i,q=mapbits(v.r,c)
  else:
   p=slot "i64"
   em "store i64 0, ptr {p}"
   H=lab()
   B=lab()
   X=lab()
   E=lab()
   jmp H
   lbl H
   i,q=mapslot(v.r,c,op("load i64, ptr {p}"))
   br(op("icmp sge i64 {i}, 0"),B,E)
   lbl B
  l=rin(rr,X)
  putv(ns[0],F(c.a[0]).k!="f"?loadv(q,c.a[0],koff c.a[0]):mv("f",op("load double, ptr {q}"),c.a[0]),asg)
  if two: putv(ns[1],loadv(q,c.a[1],kwords c.a[0]),asg)
  inner(K,rest,b,l)
  rout(rr,l)
  jmp X
  lbl X
  if not bits_: em("store i64 {op("add i64 {i}, 1")}, ptr {p}")
  jmp H
  lbl E
  return
 ec=F c.a[0]
 if c.k=="X":
  n=op("mul i64 {hlen v.r}, {hwid v.r}")
  f=frb("0",n,"1",0)
  l=rin(rr,f.nx)
  putel(ns,loadp(gat(hdr(v.r,0),f.i,ec),ec),ec,f.i,asg)
  inner(K,rest,b,l)
  rout(rr,l)
  fre f
  return
 p=slot "i64"
 em "store i64 0, ptr {p}"
 H=lab()
 B=lab()
 X=lab()
 E=lab()
 br(op("icmp ne i64 {hlen v.r}, 0"),B,E)
 lbl B
 i=op("load i64, ptr {p}")
 l=rin(rr,X)
 putel(ns,loadp(gat(hdr(v.r,0),i,ec),ec),ec,i,asg)
 inner(K,rest,b,l)
 rout(rr,l)
 jmp X
 lbl X
 j=op("add nuw nsw i64 {i}, 1")
 em "store i64 {j}, ptr {p}"
 br(op("icmp ult i64 {j}, {hlen v.r}"),B,E)
 lbl E
# element q of a list becomes the loop variables
putel(ns,q,ec,i,asg)=
 if ec.k=="T" and ec.n=="" and len ns>1 and len ec.a==len ns:
  for j,n in ns: putv(n,val(op("extractvalue {lt ec} {q.r}, {j}"),ec.a[j]),asg)
 else:
  if len ns==2: putv(ns[0],vib(i,32),asg)
  putv(last ns,q,asg)
mkind(c)=
 k=F c.a[0]
 k.k=="T"?len k.a+1:int(k.k=="S")
# number and address of the next used map slot from i on
mapslot(h,c,i)=
 es=kwords c.a[0]+words c.a[1]
 j=call("i64","rt_mnext",["i32 {h}","i64 {i}","i64 {mkind c}","i64 {es}"])
 a=addr(hdr(h,0),0)
 q=op("getelementptr i64, ptr {a}, i64 {op("mul i64 {j}, {es}")}")
 j,q
# loop over a map that its body does not change: follow the occupancy bits of 64 slots at a time
mapbits(h,c)=
 p=slot "i64"
 w=slot "i64"
 em "store i64 0, ptr {p}"
 em "store i64 0, ptr {w}"
 H=lab()
 G=lab()
 B=lab()
 X=lab()
 E=lab()
 es=kwords c.a[0]+words c.a[1]
 jmp H
 lbl H
 m=op("load i64, ptr {w}")
 br(op("icmp ne i64 {m}, 0"),B,G)
 lbl G
 r=call("\{ i64, i64 \}","rt_mocc",["i32 {h}","i64 {op("load i64, ptr {p}")}","i64 {mkind c}","i64 {es}"])
 z=op("extractvalue \{ i64, i64 \} {r}, 0")
 em "store i64 {z}, ptr {w}"
 em("store i64 {op("extractvalue \{ i64, i64 \} {r}, 1")}, ptr {p}")
 br(op("icmp ne i64 {z}, 0"),H,E)
 lbl B
 a=op("sub i64 {op("load i64, ptr {p}")}, 64")
 i=op("add i64 {a}, {call("i64","llvm.cttz.i64",["i64 {m}","i1 true"])}")
 em("store i64 {op("and i64 {m}, {op("add i64 {m}, -1")}")}, ptr {w}")
 d=addr(hdr(h,0),0)
 q=op("getelementptr i64, ptr {d}, i64 {op("mul i64 {i}, {es}")}")
 H,X,E,i,q
# may code x insert into or delete from a map of alias class c?
RMUT=set "push insert del clear resize pop"
isalias(i,q,me)=
 if q.id in i.ty: if F(i.ty[q.id]).id==me: return 1
 if q.k=="var":
  if q.s in i.vars: if F(i.vars[q.s]).id==me: return 1
  if q.s in MAIN.vars: if F(MAIN.vars[q.s]).id==me: return 1
 0
remaps(i,x,c,seen)=
 me=F(c).id
 for q in walk x:
  ts=nolist()
  if q.k=="set": ts=q.a[0].a
  elif q.k=="aug": ts=[q.a[0]]
  elif q.k=="call" and not q.id in i.calls and q.s in RMUT: ts=[q.a[1].a[0]]
  for t in ts: for y in walk t: if y.k=="idx" and isalias(i,y.a[0],me) or y==t and isalias(i,y,me): return 1
  if q.k=="call" and q.id in i.calls:
   j=i.calls[q.id]
   if not j.name in seen:
    seen[j.name]=1
    if remaps(j,L j.f.body,c,seen): return 1
 0
# loop over every map entry: q address, n running number
esb(h,c)=
 if not oSM:
  k=slot "i64"
  em "store i64 0, ptr {k}"
  H,X,E,i,q=mapbits(h,c)
  return Es(0,k,"",H,X,E,op("load i64, ptr {k}"),i,q)
 p=slot "i64"
 k=slot "i64"
 em "store i64 0, ptr {p}"
 em "store i64 0, ptr {k}"
 H=lab()
 B=lab()
 E=lab()
 jmp H
 lbl H
 i,q=mapslot(h,c,op("load i64, ptr {p}"))
 br(op("icmp sge i64 {i}, 0"),B,E)
 lbl B
 Es(1,k,p,H,"",E,op("load i64, ptr {k}"),i,q)
ese(s)=
 if not s.sm:
  jmp s.nx
  lbl s.nx
 else: em("store i64 {op("add i64 {s.i}, 1")}, ptr {s.p}")
 em("store i64 {op("add i64 {s.n}, 1")}, ptr {s.k}")
 jmp s.h
 lbl s.en
mlen(h)=op("zext i32 {op("and i32 {hdr(h,1)}, 2147483647")} to i64")
# types of lists that code x may make longer, including the functions it calls
growing(i,x,seen,r)=
 for q in walk x:
  if q.k=="aug" and q.s=="+" and tyi(i,q.a[0]).k=="L": r[show i.ty[q.a[0].id]]=1
  elif q.k=="call":
   if q.id in i.calls:
    c=i.calls[q.id]
    if not c.name in seen:
     seen[c.name]=1
     growing(c,L c.f.body,seen,r)
   elif q.s=="push" or q.s=="insert" or q.s=="resize": r[show i.ty[q.a[1].a[0].id]]=1
# no code in the program can shorten the list, string or matrix e
fixedlen(e)=
 c=gty e
 c.k=="X" or c.k=="S" or c.k=="L" and (not SHRINKS or not c.id in MUT)
insafe(a,d,n,m,c)=
 for k in SAFE: if k.d==d and k.m==m and k.c==c and k.a==a and k.n==n: return 1
 0
safeadd(a,d,n,m,c)=
 if not insafe(a,d,n,m,c): SAFE.push(Sf(a,d,n,m,c))
# length of dimension d of array variable a
dimlen(a,d)=
 k=vk(GI,a)
 if k in DIR: return str DIR[k].z[d]
 v=getvar a
 F(v.t).k=="S"?op("lshr i64 {v.r}, 35"):d==0?hlen v.r:hwid v.r
SOFTNO=set "for while red comp redarr slice"
# index checks that only some iterations perform: condition that they can never fail, or "".  What it proves goes to ks
soften(n,l,H,rest,b,asg,ks)=
 if oSM or NOKERN or COLD>0: return ""
 ns=walk L [L rest,b]
 if len ns>120: return ""
 for q in ns: if q.k in SOFTNO or q.k=="call" and q.id in GI.calls: return ""
 ok=""
 gr={}
 hg=0
 for e in ns:
  if e.k!="idx" or e.a[0].k!="var" or e.a[0].s in asg: continue
  tk=gty(e.a[0]).k
  if tk!="L" and tk!="X" and tk!="S" or not fixedlen e.a[0]: continue
  for d,q in e.a[1].a:
   a=e.a[0].s
   m,c=offset(q,n)
   if d and tk!="X" or m==0 or insafe(a,d,n,m,c): continue
   h=0
   for y in ks: if y.a==a and y.d==d and y.m==m and y.c==c: h=1
   if h: continue
   if not hg:
    growing(GI,L [L rest,b],nocur(),gr)
    hg=1
   if not vk(GI,a) in DIR and show gty e.a[0] in gr: continue
   ln=dimlen(a,d)
   x=op("add i64 {op("mul i64 {l}, {m}")}, {c}")
   x=op("icmp sge i64 {x}, 0")
   y=op("sub i64 {H}, 1")
   y=op("add i64 {op("mul i64 {y}, {m}")}, {c}")
   z=op("and i1 {x}, {op("icmp slt i64 {y}, {ln}")}")
   ok=ok==""?z:op("and i1 {ok}, {z}")
   ks.push(Sf(a,d,n,m,c))
 ok
scF=[Fd("",0,0,[Fo(0,0,LB)])][:0]
scN=""
scA={"":1}
# visit unconditionally evaluated expressions
scan(e)=
 if e==nil or e.k=="$": return
 if e.k=="[":
  for q in e.a: scan q
  return
 if e.k=="idx" and e.a[0].k=="var" and not e.a[0].s in scA:
  tk=gty(e.a[0]).k
  if (tk=="L" or tk=="X" or tk=="S") and fixedlen e.a[0]: for d,q in e.a[1].a:
   if d and tk!="X": break
   m,c=offset(q,scN)
   if m:
    a=e.a[0].s
    h=0
    for f in scF: if f.a==a and f.d==d and f.m==m:
     h=1
     j=0
     while j<len f.os and f.os[j].c!=c: j+=1
     if j<len f.os: f.os[j].e=e
     else: f.os.push(Fo(m,c,e))
    if not h: scF.push(Fd(a,d,m,[Fo(m,c,e)]))
 if e.k=="cond": scan e.a[0]
 elif e.k=="bin" and (e.s=="and" or e.s=="or"): scan e.a[1]
 elif e.k!="red" and e.k!="comp" and e.k!="block" and e.k!="fmt": for q in e.a: scan q
jumps(n)=n.k=="break" or n.k=="continue" or n.k=="return"
# index checks for a[n+c] that every iteration performs become part of the loop bound
presafe(n,g,l,H,rest,b,asg)=
 global scF,scN,scA
 scF=scF[:0]
 scN=n
 scA=asg
 lim=[Lm(0,0,"",g)][:0]
 if not len rest:
  sts=b.k=="["?b.a:b.k=="block"?b.a[0].a+[b.a[1]]:[b]
  for st in sts:
   if st.k=="if" or st.k=="while" or st.k=="for":
    if st.k!="for": scan st.a[0]
    h=0
    for q in walk st: if jumps q: h=1
    if h: break
    continue
   if jumps st: break
   scan st
 elif rest[0].k=="if": scan rest[0].a[0]
 elif rest[0].k=="rng": for q in rest[0].a[1:]: scan q
 ow=g.a[2]                                     # x<len a, or range inferred from a
 if g.a[1].k=="num" and (g.a[1].s=="f"?g.a[1].f>=0.:g.a[1].i>=0) and not g.i:
  if ow.k=="dim" and ow.a[0].k=="var" and not ow.a[0].s in asg: if fixedlen ow.a[0]: safeadd(ow.a[0].s,ow.i,n,1,0)
  if ow.k=="call" and ow.s=="len" and ow.a[1].a[0].k=="var" and not ow.a[1].a[0].s in asg:
   q=ow.a[1].a[0]
   if gty(q).k=="L" or gty(q).k=="S": if fixedlen q: safeadd(q.s,0,n,1,0)
 gr={}
 fs=scF
 if len fs: growing(GI,L [L rest,b],nocur(),gr)
 for f in fs:
  if len gr and not vk(GI,f.a) in DIR and show gty f.os[0].e.a[0] in gr: continue
  os=[o in f.os,not insafe(f.a,f.d,n,o.m,o.c): o]
  if not len os: continue
  ln=dimlen(f.a,f.d)
  e=os[0].e
  lo=min(o in os: o.c)
  hi=max(o in os: o.c)
  dg=len l>0
  for ch in l: if ch<'0' or ch>'9': dg=0
  if not (dg and f.m*int l+lo>=0):
   x=f.m>1?op("mul i64 {l}, {f.m}"):l
   x=op("icmp sge i64 {op("add i64 {x}, {lo}")}, 0")
   guard(op("or i1 {x}, {op("icmp sge i64 {l}, {H}")}"),e,0)
  lim.push(Lm(f.m,hi,ln,e))
  for o in os: safeadd(f.a,f.d,n,o.m,o.c)
 lim
# (m, c) if index q is m*n+c with constants m > 0 and c, else (0, 0)
offset(q,n)=
 if q.k=="var": return int(q.s==n),0
 if q.k!="bin" or q.s!="+" and q.s!="-" and q.s!="*" and q.s!="<<": return 0,0
 o=q.s
 m,c=offset(q.a[1],n)
 k=ceval(GI,q.a[2])
 if m==0 and (o=="+" or o=="*"):
  m,c=offset(q.a[2],n)
  k=ceval(GI,q.a[1])
 if m==0 or k==NO or abs(k)>1<<20: return 0,0
 if o=="+": return m,c+k
 if o=="-": return m,c-k
 if o=="<<": k=k>=0 and k<16?1<<k:0
 k>0?m*k:0,k>0?c*k:0
