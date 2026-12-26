# code generation: typed tree -> LLVM IR.  State, types and layout, emission helpers, facts about the whole program
use rect
# value: k in i b(i1) f S h(reference) T V; r operand; t type cell; c kind of constant: 0 none 1 int 2 float 3 string
struct V k r t c ci cf cs
struct Rg m mk body op h0
struct Hh node body r
struct Lp nx en r n
struct Sf a d n m c
struct Dr n own z ec small two
struct Tt k z ps
struct Ev t ls
struct Trp ln kind l
FAST="reassoc nsz contract"
NO=1<<63
oTR=""
oCPU=""
oFE=""
oVB=32
oWIN=1
oCC="fastcc"
oPR=""
oSM=0
nos()=[""][:0]
noi()=[0][:0]
GLOB=nos()
DECL={"":""}
del(DECL,"")
STRS={}
NSTR=0
FUNS=nos()
MD=["!0 = !\{!\"mote\"\}"]
TAGS={}
TAGN={}
HEAP=0
WINDOW=0
HASREG=0
ONLYW=0
LAYO={}
LAYZ={}
TIDS={}
TYPES=[Tt(0,0,noi()),Tt(0,0,noi())]
RI=[MAIN][:0]
VALS={}
MUT={0:0}
GVIEWS={}
PRIV={}
DIR={"":Dr("",MAIN,noi(),new(),0,0)}
del(DIR,"")
DIRK=nos()
SHP={"":noi()}
GDIR={}
CONST={}
SETC={}
CSTR={}
LASTV={}
LASTC={"":new()}
# --- state of one function
GI=MAIN
TN=0
OUT=nos()
ALLN=nos()
ALLT={}
TRAPS=[Trp(0,0,"")][:0]
LOOPS=[Lp("","",Hh(nil,nil,nil),0)][:0]
BIND={"":V("","",nil,0,0,0.,"")}
REGS=[Rg("","",nil,"","")][:0]
SAFE=[Sf("",0,"",0,0)][:0]
VO={"":nos()}
ALIVE={}
BLK=""
ISMAIN=0
NAMES={}
FREG=Rg("","",nil,"","")
NMATH=0
CONT=""
COLD=-1
NOKERN=0
INSUM=0
LB=L []
DIRDIMS=noi()
LASTUSE=LB
hexfl(x)=
 v=bits x
 r=""
 for i<16: r+=chr "0123456789ABCDEF"[(v>>>(60-4*i))&15]
 "0x"+r
ci(x)=V("i",str x,nil,1,x,0.,"")
cb(x)=V("b","",nil,1,x,0.,"")
VOID()=V("V","",nil,0,0,0.,"")
mv(k,r,t)=V(k,r,t,0,0,0.,"")
vi(r)=mv("i",r,I 63)
vib(r,b)=mv("i",r,I b)
vb(r)=mv("b",r,I 1)
vf(r)=mv("f",r,FL())
vs(r)=mv("S",r,SS())
own(i,n)="." in n or i==MAIN or n in i.f.loc
vk(i,n)=(own(i,n)?i.name:"main")+"|"+n
gvar(i,n)="." in n or n in i.f.loc or n in GL
tyi(i,e)=F(i.ty[e.id])
gty(e)=F(GI.ty[e.id])
# variables a set or aug statement assigns
tv(n)=
 r=nolist()
 if n.k=="set": q=n.a[0].a
 elif n.k=="aug": q=[n.a[0]]
 else: return r
 for t in q:
  if t.k=="var": r.push(t)
  elif t.k=="tup": for y in t.a[0].a: if y.k=="var": r.push(y)
 r
# --- program
genrun()=
 global RI,GLOB
 RI=allinsts()
 valuestructs()
 mutations()
 constants()
 direct()
 analyse()
 for i in RI: gfunction i
 if len GCOL: collectall()
 typetable()
 w=oVB*8
 at="\"target-cpu\"=\"{oCPU}\" \"target-features\"=\"{oFE}\" \"prefer-vector-width\"=\"{w}\" \"min-legal-vector-width\"=\"{w}\""
 for n in sort keys SHARED: if n in MAIN.vars: GLOB.push("@g.{n} = internal global {lt(MAIN.vars[n])} {zero(MAIN.vars[n])}")
 for q in sort keys GVIEWS: GLOB.push("{q} = internal global i32 0")
 GLOB.push("@nilhdr = internal constant [4 x i32] zeroinitializer, align 8")
 nr=""
 h="@H = external global [0 x i8]"
 if oWIN:
  nr="noredzone "
  at=nr+at
  h+=", !absolute_symbol !{len MD}"
  MD.push("!{len MD} = !\{i64 0, i64 2147483648\}")
 r=["target triple = \"{oTR}\"",h]
 for x in GLOB: r.push(x)
 for x in FUNS: r.push(x)
 for x in sort vals DECL: r.push(x)
 r.push("attributes #0 = \{ nounwind {at} \}")
 r.push("attributes #1 = \{ nounwind minsize optsize {at} \}")
 r.push("attributes #2 = \{ cold noreturn nounwind \}")
 r.push("attributes #3 = \{ nounwind {nr}\"target-cpu\"=\"{oCPU}\" \"target-features\"=\"{oFE}\" \"prefer-vector-width\"=\"{min(w,256)}\" \}")
 for x in MD: r.push(x)
 r.join("\n")+"\n"
# small structs whose fields are never assigned, that are never nil and never compared, are values: they live inside lists,
# maps, other structs and registers instead of behind a reference
vBAD2={}
vsname(i,e)=
 if e.id in i.ty: c=F(i.ty[e.id])
 elif e.k=="var": c=F((own(i,e.s)?i:MAIN).vars[e.s])
 else: c=new()
 c.k=="R"?c.n:""
ssize(n,seen)=
 if n in seen: return 99
 if n in vBAD2: return 1
 r=0
 for f in FORD[n]: r+=csize(FIELDS[n][f],seen+[n])
 r
csize(c,seen)=
 c=F c
 if c.k=="R": return ssize(c.n,seen)
 if c.k!="T": return 1
 r=0
 for x in c.a: r+=csize(x,seen)
 r
valuestructs()=
 global vBAD2,VALS
 vBAD2=copy NILABLE
 for i in RI: for n in walk L i.f.body:
  k=n.k
  q=nolist()
  if k=="if" or k=="while" or k=="cond": q=[n.a[0]]
  elif k=="un": q=[n.a[1]]
  elif k=="bin": q=[n.a[1],n.a[2]]
  elif k=="nary": q=n.a[1].a
  elif k=="red" and (n.s=="any" or n.s=="all" or n.s=="count"): q=[n.a[2]]
  elif k=="set": q=[t in n.a[0].a,t.k=="fld": t.a[0]]
  elif k=="aug":
   if n.a[0].k=="fld": q=[n.a[0].a[0]]
  elif k=="call" and n.s in FIELDS and not n.id in i.calls:
   for f in FORD[n.s][len n.a[1].a:]:
    c=F(FIELDS[n.s][f])
    if c.k=="R": vBAD2[c.n]=1
  for x in q:
   m=vsname(i,x)
   if m!="": vBAD2[m]=1
 while 1:
  more=[n in SNAMES,not n in vBAD2 and ssize(n,nos())>4: n]
  if not len more: break
  for n in more: vBAD2[n]=1
 for n in SNAMES: if not n in vBAD2 and len FORD[n]: VALS[n]=1
 if not len VALS: return
 seen={}
 todo=nocells()
 for i in RI:
  for _,c in i.vars: todo.push(c)
  for c in i.ps: todo.push(c)
  todo.push(i.ret)
  for _,c in i.ty: todo.push(c)
 for n in SNAMES: for f in FORD[n]: todo.push(FIELDS[n][f])
 while len todo:
  c=F(pop todo)
  if c.id in seen: continue
  seen[c.id]=1
  for x in c.a: todo.push(x)
  if c.k=="R" and c.n in VALS:
   c.k="T"
   c.a=[f in FORD[c.n]: FIELDS[c.n][f]]
   for x in c.a: todo.push(x)
# --- call graph facts: which functions allocate, which are hot, whether regions are used at all
INPUTS=set "lines words ints input line"
SIDE=set "put bytes write exit read run env has drop warn"
isloop(n)=n.k=="for" or n.k=="while" or n.k=="red" or n.k=="comp"
greach(i,seen)=
 for k in i.cl:
  c=i.calls[k]
  if not c.name in seen:
   seen[c.name]=1
   greach(c,seen)
analyse()=
 global HASREG,WINDOW,ONLYW
 for i in RI:
  i.alloc=0
  i.hot=0
  i.loops=0
  for n in walk L i.f.body: if isloop n or n.k=="redarr": i.loops=1
 ch=1
 while ch:
  ch=0
  for i in RI: if not i.alloc and allocs(i,L i.f.body):
   i.alloc=1
   ch=1
 for i in RI:
  i.quiet=1
  for n in walk L i.f.body: if n.k=="expr" or n.k=="call" and not n.id in i.calls and n.s in SIDE: i.quiet=0
 ch=1
 while ch:
  ch=0
  for i in RI: if i.quiet: for k in i.cl: if not i.calls[k].quiet:
   i.quiet=0
   ch=1
   break
 for i in RI:
  seen={}
  greach(i,seen)
  if i.name in seen: i.hot=1
  for n in walk L i.f.body: if isloop n: for q in walk n: if q.k=="call" and q.id in i.calls: i.calls[q.id].hot=1
 ch=1
 while ch:
  ch=0
  for i in RI: if i.hot: for k in i.cl: if not i.calls[k].hot:
   i.calls[k].hot=1
   ch=1
 st={}
 for i in RI: for n in walk L i.f.body: if n.k=="var" and n.s in INPUTS and not gvar(i,n.s): st[n.s]=1
 ONLYW=len st==1 and "words" in st
 for i in RI:
  if i!=MAIN and wantfreg i: HASREG=1
  for n in walk L i.f.body: if isloop n and wantregion(i,n):
   HASREG=1
   if n.k!="while":
    g=(n.k=="red"?n.a[1]:n.a[0]).a[0]
    if g.k=="each" and stream(i,g.a[1]): WINDOW=1
ALLOC=set "str chr split join replace upper lower sort rev copy keys vals read bytes env exepath"
allocs(i,x)=
 w=walk x
 skip={0:1}
 for n in w: if n.k=="set" and n.a[0].a[0].k=="var" and vk(i,n.a[0].a[0].s) in DIR: skip[n.a[1].a[0].id]=1
 sk2=nolist()
 for q in w: if q.id in skip:
  if q.k=="bin": sk2.push(q.a[1])
 for q in sk2: skip[q.id]=1
 for q in w: if q.id in skip and q.k=="mlit": for r in q.a[0].a: skip[r.id]=1
 for n in w:
  if n.k=="each" and n.a[1].k=="lit" and len n.a[1].a[0].a>0 and len n.a[1].a[0].a<=32 and not oSM: skip[n.a[1].id]=1
  if n.k=="call" and n.s=="put" and n.a[1].a[0].k=="call" and n.a[1].a[0].s=="chr": skip[n.a[1].a[0].id]=1
 for n in w:
  if n.id in skip: continue
  k=n.k
  if k=="lit" or k=="mlit" or k=="map" or k=="typed" or k=="comp" or k=="fmt": return 1
  if k=="red" and n.s=="sort": return 1
  if k=="slice" and tyi(i,n).k=="L": return 1
  if k=="bin" and (n.s=="+" or n.s=="*"):
   c=tyi(i,n)
   if c.k=="S" or c.k=="L": return 1
  if k=="aug" and tyi(i,n.a[0]).k=="S": return 1
  if k=="var" and (n.s in INPUTS or n.s=="args") and not gvar(i,n.s): return 1
  if k=="call":
   if n.id in i.calls:
    if i.calls[n.id].alloc: return 1
   elif n.s in FIELDS and not n.s in VALS or n.s in ALLOC: return 1
 0
stream(i,x)=x.k=="var" and (x.s=="lines" or x.s=="words") and not gvar(i,x.s)
wantregion(i,n)=
 ok=1
 tok=0
 if n.k=="red":
  gs=n.a[1].a
  body=gs[0].k=="each"?L [L gs[1:],n.a[2]]:L [n.a[1],n.a[2]]
  c=tyi(i,n)
  ok=n.s!="sort" and (c.k=="i" or c.k=="f") and gs[0].k!="if"
 elif n.k=="comp":
  gs=n.a[0].a
  body=n.a[1]
  c=F(tyi(i,n).a[0])
  ok=c.k=="i" or c.k=="f"
 elif n.k=="for":
  gs=n.a[0].a
  body=L [L gs[1:],n.a[1]]
 else:
  gs=nolist()
  body=L [n.a[0],n.a[1]]
 for g in gs: if g.k=="each" and stream(i,g.a[1]): tok=1
 ok and (tok or allocs(i,body))
# functions that keep references in local variables clean up after themselves
wantfreg(i)=
 if not i.alloc: return 0
 for n in walk L i.f.body: for q in tv n: if q.s in i.vars and hasref(i.vars[q.s]) and not q.s in SHARED: return 1
 0
# --- types and layout
lt(c)=
 c=F c
 k=c.k
 if k=="i" or k=="S" or k=="": return "i64"
 if k=="f": return "double"
 if k=="T": return "\{ "+[x in c.a: lt x].join(", ")+" \}"
 k=="V"?"void":"i32"
zero(c)=
 c=F c
 c.k=="T"?"zeroinitializer":c.k=="f"?hexfl 0.:"0"
# storage form inside lists and structs: llvm type, bytes, extension
stt(c)=
 c=F c
 if c.k=="i":
  z=stz c
  return z==1?"i8":z==2?"i16":z==4?"i32":"i64"
 if c.k=="f": return c.fix=="f32"?"float":"double"
 if c.k=="S" or c.k=="": return "i64"
 c.k=="T"?lt c:"i32"
stz(c)=
 c=F c
 if c.k=="i":
  f=c.fix
  if f!="": return f=="u8"?1:f=="u16"?2:f=="u32" or f=="i32"?4:8
  return c.b<=8?1:c.b<=16?2:c.b<=32?4:8
 if c.k=="f": return c.fix=="f32"?4:8
 if c.k=="S" or c.k=="": return 8
 if c.k!="T": return 4
 o=0
 al=0
 for x in c.a:
  z=tpz x
  q=z==4?4:8
  al=max(al,q)
  o=(o+q-1)//q*q+z
 (o+al-1)//al*al
# bytes of a tuple component
tpz(x)=F(x).k=="T"?stz x:lt x=="i32"?4:8
stx(c)=
 c=F c
 if c.k=="f": return c.fix=="f32"?"fpext":""
 if c.k!="i" or stz c==8: return ""
 c.fix=="i32"?"sext":"zext"
# struct fields sorted by size: offsets by name, total size
layout(n)=
 if not n in LAYO:
  o=0
  d={}
  for z in [8,4,2,1]: for k in FORD[n]:
   q=stz FIELDS[n][k]
   if min(q,8)==z:
    d[k]=o
    o+=q
  LAYO[n]=d
  LAYZ[n]=max(8,(o+7)//8*8)
 LAYO[n]
tidkey(c,n)=
 c=F c
 if c.k=="R": return c.n
 r=c.k==""?"?":c.k
 if c.k=="i" or c.k=="f": r+=str stz c
 if len c.a and n<9: r+="("+[x in c.a: tidkey(x,n+1)].join(",")+")"
 r
# number of a type in the collector's table (0 = no references)
tid(c)=
 c=F c
 if c.k=="S": return 1
 if not c.k in REFS: return 0
 k=tidkey(c,0)
 if k in TIDS: return TIDS[k]
 n=len TYPES
 TIDS[k]=n
 TYPES.push(Tt(0,0,noi()))
 ps=noi()
 if c.k=="R":
  d=layout c.n
  for f in FORD[c.n]: ptrs(FIELDS[c.n][f],d[f],ps)
  TYPES[n]=Tt(2,LAYZ[c.n],ps)
 elif c.k=="M":
  o=8*koff(c.a[0])
  for x in c.a: o=wptrs(x,o,ps)
  TYPES[n]=Tt(4,o,ps)
 else:
  z=stz c.a[0]
  ptrs(c.a[0],0,ps)
  TYPES[n]=Tt(c.k=="X"?5:3,z,ps)
 n
ptrs(c,o,r)=
 c=F c
 if c.k=="T": for x in c.a:
  z=tpz x
  al=z==4?4:8
  o=(o+al-1)//al*al
  ptrs(x,o,r)
  o+=z
 else:
  t=tid c
  if t:
   r.push(o)
   r.push(t)
wptrs(c,o,r)=
 c=F c
 if c.k=="T":
  for x in c.a: o=wptrs(x,o,r)
  return o
 t=tid c
 if t:
  r.push(o)
  r.push(t)
 o+8
typetable()=
 w=[0,0,0]
 ix=[0,0]
 for t in TYPES[2:]:
  ix.push(len w)
  w.push(t.k)
  w.push(t.z)
  w.push(len t.ps//2)
  for p in t.ps: w.push(p)
 GLOB.push("@rt_types = constant [{len w} x i32] ["+[x in w: "i32 {x}"].join(", ")+"]")
 GLOB.push("@rt_typeix = constant [{len ix} x i32] ["+[x in ix: "i32 {x}"].join(", ")+"]")
tag(name)=
 if not name in TAGS:
  n=len MD
  MD.push("!{n} = !\{!\"{name}\", !0, i64 0\}")
  MD.push("!{n+1} = !\{!{n}, !{n}, i64 0\}")
  TAGS[name]=", !tbaa !{n+1}"
 TAGS[name]
etag(c)=
 c=F c
 tag(c.k in REFN?"ref":c.k=="S"?"str":c.k=="T"?"tup":stt c)
# --- emission helpers
em(x)=
 OUT.push("  "+x)
op(x)=
 global TN
 TN+=1
 r="%t{TN}"
 OUT.push("  {r} = {x}")
 r
lab()=
 global TN
 TN+=1
 "L{TN}"
lbl(l)=
 global BLK
 OUT.push(l+":")
 BLK=l
jmp(l)=em("br label %{l}")
br(c,a,b)=em("br i1 {c}, label %{a}, label %{b}")
brm(c,a,b,md)=em("br i1 {c}, label %{a}, label %{b}{md}")
dead()=
 l=lab()
 lbl l
sltn(ty,n)=
 global TN
 TN+=1
 if not n in ALLT:
  ALLT[n]=ty
  ALLN.push(n)
 n
slot(ty)=sltn(ty,"%x{TN+1}")
aty(a)=
 if a[0]=='{' or a[0]=='<':
  c=a[0]=='{'?'}':'>'
  j=0
  for i,x in a: if x==c and (c=='}' or j==0): j=i+1
  return a[:j]
 a[:a.find(" ")]
MAKES=set "rt_list rt_rep rt_zeros rt_sub rt_cat2 rt_matrix rt_map rt_split rt_tokens rt_ints rt_mcopy"
callx(ret,name,as_)=
 global HEAP
 rt=name=="rt_mocc"?oPR:""
 if not name in DECL: DECL[name]="declare {rt}{ret} @{name}("+[a in as_: aty a].join(", ")+")"+(name=="rt_trap"?" #2":"")
 if name.starts("rt_"): HEAP=1
 "call {rt}{ret} @{name}("+as_.join(", ")+")"
cv(name,as_)=em(callx("void",name,as_))
call(ret,name,as_)=
 r=op(callx(ret,name,as_))
 if name in MAKES: ALIVE[r]=1
 r
# shared cold block per line and reason
trap(e,kind)=
 for t in TRAPS: if t.ln==e.ln and t.kind==kind: return t.l
 l="trap{len TRAPS}"
 TRAPS.push(Trp(e.ln,kind,l))
 l
likely(k)=
 if not k in TAGN:
  TAGN[k]=len MD
  MD.push("!{len MD} = !\{!\"branch_weights\", i32 {k=="likely"?1048576:1}, i32 {k=="likely"?1:1048576}\}")
 TAGN[k]
guard(ok,e,kind)=
 if ok=="true": return
 l=lab()
 t=trap(e,kind)
 em("br i1 {ok}, label %{l}, label %{t}, !prof !{likely "likely"}")
 lbl l
unlikely(c,a,b)=em("br i1 {c}, label %{a}, label %{b}, !prof !{likely "unlikely"}")
addr(h,off)=
 a=op("shl nuw nsw i64 {op("zext i32 {h} to i64")}, 3")
 p=op("getelementptr i8, ptr @H, i64 {a}")
 off?op("getelementptr i8, ptr {p}, i64 {off}"):p
# Views: a list whose alias class (type cell) never changes its length keeps address, length and width as plain values next to every
# variable holding it.  They are read together with the variable, written with it, and refreshed when a collection moved the object.
stable(c,p)=
 c=F c
 if oSM or not (c.k=="X" or c.k=="L" and not c.id in MUT): return 0
 if p=="" or not len PRIV: return 1
 not (GI.name+"|"+(p.starts("%v.")?p[3:]:p)) in PRIV
hf(c)=F(c).k=="X"?[0,1,3]:[0,1]
# header fields of a list value; nil reads as an empty list
look(r,c)=
 if r in VO: return VO[r]
 if r in ALIVE: b=addr(r,0)
 else:
  z=op("icmp eq i32 {r}, 0")
  b=op("select i1 {z}, ptr @nilhdr, ptr {addr(r,0)}")
 v=["","","",""]
 for f in hf c:
  q=f?op("getelementptr i8, ptr {b}, i64 {4*f}"):b
  v[f]=op("load i32, ptr {q}, align 4{tag "hdr"}")
 v
vslot(p,f)=
 q="{p}.v{f}"
 if p[0]=='@':
  GVIEWS[q]=1
  return q
 sltn("i32",q)
gtag(p)=p[0]=='@'?tag "global":""
keepview(p,r,c)=
 if stable(c,p):
  v=look(r,c)
  for f in hf c: em("store i32 {v[f]}, ptr {vslot(p,f)}{gtag p}")
# alias classes of lists that anything in the program lengthens or shortens
MUTS=set "push pop insert resize clear"
pOK={}
pBAD={}
pMUT={"":[Ev(0,nolist())]}
pESC={"":[Ev(0,nolist())]}
pCLK=0
pI=MAIN
mnote(i,q,pr)=
 if q.k=="var" and q.s in pr:
  PRIV[i.name+"|"+q.s]=1
  return
 if q.id in i.ty: MUT[F(i.ty[q.id]).id]=1
 elif q.k=="var":
  j=own(i,q.s)?i:MAIN
  if q.s in j.vars: MUT[F(j.vars[q.s]).id]=1
mutations()=
 for i in RI:
  pr=privates i
  for n in walk L i.f.body:
   if n.k=="aug": mnote(i,n.a[0],pr)
   elif n.k=="call" and not n.id in i.calls and n.s in MUTS: mnote(i,n.a[1].a[0],pr)
   elif n.k=="comp" and n.rec!="": mnote(i,n,pr)
NEWS=set "lit comp typed slice mlit"
FRSH=set "copy split keys vals rev"
FREE1=set "len push pop insert resize clear swap join copy rev sort bytes"
pfresh(e)=e.k in NEWS or e.k=="bin" and (e.s=="+" or e.s=="*") and tyi(pI,e).k=="L" or e.k=="call" and not e.id in pI.calls and e.s in FRSH
event(m,v,ls)=
 global pCLK
 pCLK+=1
 if m:
  if not v in pMUT: pMUT[v]=[Ev(0,ls)][:0]
  pMUT[v].push(Ev(pCLK,ls))
 else:
  if not v in pESC: pESC[v]=[Ev(0,ls)][:0]
  pESC[v].push(Ev(pCLK,ls))
# free: the occurrence of a variable in this place does not create another reference.  ls: enclosing loops, outermost first
see(e,free,ls)=
 if e==nil or e.k=="$": return
 k=e.k
 a=e.a
 if k=="[": for x in a: see(x,free,ls)
 elif k=="var":
  if not free: event(0,e.s,ls)
 elif k=="set":
  see(a[1],0,ls)
  for j,t in a[0].a:
   if t.k=="var":
    if len a[0].a==len a[1].a and pfresh a[1].a[j]: pOK[t.s]=1
    else: pBAD[t.s]=1
   elif t.k=="tup": for q in t.a[0].a:
    if q.k=="var": pBAD[q.s]=1
    else: see(q,0,ls)
   else: see(t,0,ls)
 elif k=="aug":
  see(a[2],e.s=="extend",ls)
  see(a[0],1,ls)
  if a[0].k=="var": event(1,a[0].s,ls)
 elif k=="idx" or k=="slice" or k=="dim":
  see(a[0],1,ls)
  for x in a[1:]: see(x,0,ls)
 elif k=="each":
  for q in a[0].a: pBAD[q.s]=1
  see(a[1],1,ls)
 elif k=="rng":
  pBAD[e.s]=1
  for x in a[1:]: see(x,0,ls)
 elif k=="redarr": see(a[1],1,ls)
 elif k=="return": see(a[0],a[0]!=nil and a[0].k=="var",ls)
 elif isloop e: for x in a: see(x,0,ls+[e])
 elif k=="call" and not e.id in pI.calls and e.s in FREE1 and len a[1].a:
  for x in a[1].a[1:]: see(x,0,ls)
  x=a[1].a[0]
  see(x,1,ls)
  if x.k=="var" and e.s in MUTS: event(1,x.s,ls)
 else: for x in a: see(x,0,ls)
# may a change follow a hand-over?
late(v)=
 if not v in pMUT or not v in pESC: return 0
 for x in pMUT[v]: for y in pESC[v]:
  if y.t<x.t: return 1
  z=LB
  h=0
  for p in x.ls: for q in y.ls: if p==q:
   z=p
   h=1
  if h and not (z.k=="for" and born(v,z.a[1])): return 1
 0
# local variables that only ever hold lists created right there, and whose last change comes before the list is handed on:
# changing such a list cannot change the list of any other variable
privates(i)=
 global pOK,pBAD,pMUT,pESC,pCLK,pI
 pOK={}
 pBAD={}
 pMUT={}
 pESC={}
 pCLK=0
 pI=i
 for p in i.f.ps: pBAD[p]=1
 for n in keys SHARED: if not "." in n: pBAD[n]=1
 see(L i.f.body,0,nolist())
 r={}
 for v in keys pOK: if not v in pBAD and not late v: r[v]=1
 r
hdr(h,f)=
 if h in VO:
  v=VO[h]
  if v[f]!="": return v[f]
 op("load i32, ptr {addr(h,4*f)}, align 4{tag "hdr"}")
hlen(h)=op("zext i32 {hdr(h,1)} to i64")
hwid(h)=op("zext i32 {hdr(h,3)} to i64")
algn(c)=
 z=stz c
 F(c).k!="T"?min(z,8):z%8?4:8
# load an element of type c from address p
loadp(p,c)=
 c=F c
 r=op("load {stt c}, ptr {p}, align {algn c}{etag c}")
 x=stx c
 if x!="": r=op("{x} {stt c} {r} to {lt c}")
 val(r,c)
narrow(r,c)=stx c!=""?op("{F(c).k=="f"?"fptrunc":"trunc"} {lt c} {r} to {stt c}"):r
storep(p,v,c)=
 r=narrow(conv(v,c),c)
 em("store {stt c} {r}, ptr {p}, align {algn c}{etag c}")
val(r,c)=
 c=F c
 k=c.k
 mv(k=="" or k=="i"?"i":k=="f" or k=="S" or k=="T" or k=="V"?k:"h",r,c)
isn(v)=v.k=="i" or v.k=="b"
flc(v)=hexfl(v.c==2?v.cf:float v.ci)
# operand of value v in the representation of type c
conv(v,c)=
 c=F c
 if v.k=="V": return zero c
 if c.k=="f":
  if v.k=="f": return v.r
  if v.c: return flc v
  return op("sitofp i64 {i64 v} to double")
 if c.k=="i" or c.k=="":
  if isn v: return i64 v
  return v.k=="h"?op("zext i32 {v.r} to i64"):v.k=="f"?op("fptosi double {v.r} to i64"):v.r
 if c.k=="T":
  if lt c==lt v.t: return v.r
  r="undef"
  for j,x in c.a:
   q=val(op("extractvalue {lt v.t} {v.r}, {j}"),F(v.t).a[j])
   r=op("insertvalue {lt c} {r}, {lt x} {conv(q,x)}, {j}")
  return r
 v.r
i64(v)=
 if v.k=="b": return v.c?str v.ci:op("zext i1 {v.r} to i64")
 v.k=="f"?op("fptosi double {v.r} to i64"):v.r
# is a constant value true?
ctrue(v)=v.c==1?v.ci!=0:v.c==2?v.cf!=0.:v.cs!=""
b1(v)=
 if v.c: return ctrue v?"true":"false"
 if v.k=="b": return v.r
 if v.k=="i": return op("icmp ne i64 {v.r}, 0")
 if v.k=="f": return op("fcmp une double {v.r}, {hexfl 0.}")
 if v.k=="S": return op("icmp ugt i64 {v.r}, 34359738367")
 if v.k!="h": fail "no truth value"
 k=F(v.t).k
 k=="L" or k=="X" or k=="M"?op("icmp ne i32 {hdr(v.r,1)}, 0"):op("icmp ne i32 {v.r}, 0")
nat(e)=
 c=gty e
 c.k=="i" and c.b<63
# --- functions
gfunction(i)=
 global GI,TN,VO,ALIVE,OUT,ALLN,ALLT,TRAPS,LOOPS,BIND,REGS,SAFE,BLK,ISMAIN,NAMES,FREG
 GI=i
 TN=0
 VO={}
 ALIVE={}
 OUT=nos()
 ALLN=nos()
 ALLT={}
 TRAPS=TRAPS[:0]
 LOOPS=LOOPS[:0]
 BIND={}
 REGS=REGS[:0]
 SAFE=SAFE[:0]
 BLK="entry"
 ISMAIN=i==MAIN
 NAMES={}
 for n in walk L i.f.body: if n.k=="var": NAMES[n.s]+=1
 ps=nos()
 if not ISMAIN: for j,p in i.f.ps:
  c=i.ps[j]
  if p in i.vars: vc=i.vars[p]
  else: vc=c
  NAMES[p]+=1
  ps.push("{lt c} %a{j}")
  r=conv(val("%a{j}",c),vc)
  em("store {lt vc} {r}, ptr {varp p}")
  keepview(varp p,r,vc)
 FREG=nil
 if not ISMAIN and wantfreg i:
  h=Hh(nil,nil,nil)
  openfn(h)
  FREG=h.r
 blockl(i.f.body)
 rk=F(i.ret).k
 ret=ISMAIN or rk=="V" or rk==""?"void":lt i.ret
 if FREG!=nil: _=finish(nil)
 em(ret=="void"?"ret void":"ret {ret} {zero i.ret}")
 for t in TRAPS:
  lbl t.l
  cv("rt_trap",["i64 {t.ln<<4|t.kind}"])
  em "unreachable"
 hot=(i.hot or i.loops) and not oSM
 r=[ISMAIN?"define void @mote_main() {oSM?"#1":"#3"} \{":"define internal {oCC} {ret} @f.{i.name}({ps.join(", ")}) {hot?"#3":"#1"} \{","start:"]
 for k in ALLN:
  t=ALLT[k]
  r.push("  {k} = alloca {t}, align {t[0]==91?16:8}")
 for k in ALLN: if k.starts("%v."):
  t=ALLT[k]
  r.push("  store {t} {t[0]=='i'?"0":t=="double"?hexfl 0.:"zeroinitializer"}, ptr {k}")
 r.push("  br label %entry")
 r.push("entry:")
 dd=0
 for l in OUT:                              # instructions after a terminator are dropped
  if l[0]!=' ': dd=0
  if not dd: r.push(l)
  if l.starts("  br ") or l.starts("  ret ") or l.starts("  unreachable"): dd=1
 r.push("\}")
 text=r.join("\n")
 if ISMAIN: FUNS.push(text)
 else: unfold(i,text,r)
occurs(t,s)=
 n=0
 i=t.find(s)
 while i>=0:
  n+=1
  i=t.find(s,i+len s)
 n
# a small recursive function is inlined into itself a few times: fewer calls, and conditions known from the outer level fall away
unfold(i,text,ls)=
 me="@f.{i.name}("
 cc="call "+oCC
 c=0
 for l in ls: if cc in l and me in l: c+=occurs(l,cc)
 n=len ls-1
 lv=0
 if not (oSM or not c or FREG!=nil or i.loops or not i.hot):
  tot=n
  p=c
  while lv<3 and tot+n*p<=1200:
   lv+=1
   tot+=n*p
   p*=c
 if not lv:
  FUNS.push(text)
  return
 j=text.find("\n")
 head=text[:j]
 body=text[j+1:]
 for k<lv+1:
  h=head
  if k:
   h=head.replace(me,"@f.{i.name}.in{k}(")
   h=h[:h.find(" #",len h-6)]+" alwaysinline #0 \{"
  z=(k+1)%(lv+1)
  FUNS.push(h+"\n"+body.replace(me,z?"@f.{i.name}.in{z}(":me))
islocal(n)="." in n or ISMAIN or n in GI.f.loc
vcell(n)=F((islocal n?GI:MAIN).vars[n])
varp(n)=n in SHARED and not "." in n and (ISMAIN or not n in GI.f.loc)?"@g."+n:sltn(lt vcell n,"%v."+n)
# --- constants, and arrays whose shape is known at compile time
constants()=
 for i in RI: for n in walk L i.f.body: for q in tv n: SETC[vk(i,q.s)]+=n.k=="aug"?2:1
 for i in RI: for p in i.f.ps: SETC[vk(i,p)]+=2
 for _<3: for i in RI: for st in i.f.body: if st.k=="set" and len st.a[0].a==len st.a[1].a: for j,t in st.a[0].a: if t.k=="var":
  k=vk(i,t.s)
  if SETC[k]==1:
   v=st.a[1].a[j]
   c=ceval(i,v)
   if v.k=="str": CSTR[k]=v.s
   if c!=NO: CONST[k]=c
BIG=4611686018427387904.
# integer value of a constant expression, or NO
ceval(i,e)=
 k=e.k
 if k=="num": return e.s=="f"?NO:e.i
 if k=="var":
  q=vk(i,e.s)
  return q in CONST?CONST[q]:NO
 if k=="un" and e.s=="-":
  c=ceval(i,e.a[1])
  return c==NO?NO:-c
 if k!="bin": return NO
 o=e.s
 if not o in CEV: return NO
 x=ceval(i,e.a[1])
 y=ceval(i,e.a[2])
 if x==NO or y==NO or (o=="//" or o=="%") and y==0 or (o=="**" or o=="<<") and (y<0 or y>=63): return NO
 f=float x
 g=float y
 if o=="+": return abs(f+g)<BIG?x+y:NO
 if o=="-": return abs(f-g)<BIG?x-y:NO
 if o=="*": return abs(f*g)<BIG?x*y:NO
 if o=="//": return abs(f)<BIG?x//y:NO
 if o=="%": return x%y
 if o=="<<": return abs(x)<1<<(62-y)?x<<y:NO
 r=1
 for _<y:
  if abs(float r*f)>=BIG: return NO
  r*=x
 r
CEV=set "+ - * // ** << %"
eql(a,b)=
 if len a!=len b: return 0
 for i,x in a: if x!=b[i]: return 0
 1
srng(i,g)=
 if g.k!="rng" or g.a[3]!=nil: return NO
 lo=ceval(i,g.a[1])
 hi=ceval(i,g.a[2])
 h=g.a[2]
 if hi==NO and h.k=="dim" and h.a[0].k=="var":
  k=vk(i,h.a[0].s)
  if k in SHP and h.i<len SHP[k]: hi=SHP[k][h.i]
 lo==NO or hi==NO?NO:max(0,hi-lo+(g.i!=0))
# constant extents of a new list or matrix, or an empty list
shape(i,x)=
 r=noi()
 if x.k=="lit": r=[len x.a[0].a]
 elif x.k=="mlit": r=[len x.a[0].a,len x.a[0].a[0].a[0].a]
 elif x.k=="comp":
  gs=x.a[0].a
  if len gs!=(tyi(i,x).k=="X"?2:1): return r
  r=[g in gs: srng(i,g)]
 elif x.k=="typed": r=[ceval(i,x.a[1])]
 elif x.k=="bin" and x.s=="*" and x.a[1].k=="lit" and len x.a[1].a[0].a==1: r=[ceval(i,x.a[2])]
 n=1
 for q in r:
  if q<=0 or q>1<<28: return noi()
  n*=q
 n>1<<28?noi():r
struct Sh k n i z ec
struct Site i n
# variables holding number arrays of one constant shape that are only indexed, iterated and measured: no header, no heap
direct()=
 for again<3:
  ok=[Sh("","",MAIN,noi(),new())][:0]
  at={}
  bad_={}
  good={}
  sites={"":[Site(MAIN,LB)][:0]}
  for i in RI: for n in walk L i.f.body:
   if n.k=="set" and len n.a[0].a==1 and len n.a[1].a==1 and n.a[0].a[0].k=="var" and n.a[1].a[0].rec=="":
    t=n.a[0].a[0]
    k=vk(i,t.s)
    ow=own(i,t.s)
    c=F((ow?i:MAIN).vars[t.s])
    z=noi()
    if c.k=="L" or c.k=="X":
     ec=F c.a[0]
     if (ec.k=="i" or ec.k=="f") and not (ow and t.s in i.f.ps): z=shape(i,n.a[1].a[0])
    if len z and not k in SHP: SHP[k]=z
    if len z and (not k in at or eql(ok[at[k]].z,z)):
     sh=Sh(k,t.s,ow?i:MAIN,z,F c.a[0])
     if k in at: ok[at[k]]=sh
     else:
      at[k]=len ok
      ok.push(sh)
     good[t.id]=1
     if not k in sites: sites[k]=[Site(i,n)][:0]
     sites[k].push(Site(i,n))
    else: bad_[k]=1
   if (n.k=="idx" or n.k=="dim") and n.a[0].k=="var": good[n.a[0].id]=1
   if n.k=="call" and (n.s=="len" or n.s=="swap") and not n.id in i.calls: if n.a[1].a[0].k=="var": good[n.a[1].a[0].id]=1
   if (n.k=="each" or n.k=="redarr" and not n.s.starts("arg")) and n.a[1].k=="var": good[n.a[1].id]=1
  for i in RI: for n in walk L i.f.body: if n.k=="var" and not n.id in good:
   k=vk(i,n.s)
   if k in at: bad_[k]=1
  for q in ok:
   k=q.k
   if k in bad_:
    dirdrop k
    continue
   n=stz q.ec
   for y in q.z: n*=y
   small=n<=1024 and not (q.n in SHARED and not "." in q.n)
   if not small and (q.i!=MAIN or n>1<<30):               # large arrays of functions stay on the heap (recursion)
    dirdrop k
    continue
   two=0
   if len sites[k]>1: for y in sites[k]: if usesvar(y.n.a[1],q.n): two=1
   if not k in DIR: DIRK.push(k)
   DIR[k]=Dr(q.n,q.i,q.z,q.ec,small,two)
 tot=0
 for k in copy DIRK:
  d=DIR[k]
  if d.small: continue
  tot+=dcount d*stz d.ec*(1+d.two)
  if tot>1<<30: dirdrop k
dirdrop(k)=
 global DIRK
 if k in DIR:
  del(DIR,k)
  DIRK=[x in DIRK,x!=k: x]
dcount(d)=
 n=1
 for q in d.z: n*=q
 n
dirptr(k)=
 d=DIR[k]
 n=dcount d
 t=stt d.ec
 if d.small: return sltn("[{n} x {t}]","%l."+d.n)
 g="@d."+d.n
 if not g in GDIR:
  GDIR[g]=1
  GLOB.push("{g} = internal global [{n} x {t}] zeroinitializer, align 64")
  if d.two:
   GLOB.push("{g}.b = internal global [{n} x {t}] zeroinitializer, align 64")
   GLOB.push("{g}.p = internal global ptr {g}")
   GLOB.push("{g}.q = internal global ptr {g}.b")
 d.two?op("load ptr, ptr {g}.p{tag "global"}"):g
isdir(x)=x.k=="var" and vk(GI,x.s) in DIR
dirat(k,i,p)=op("getelementptr {stt DIR[k].ec}, ptr {p==""?dirptr k:p}, i64 {i}")
# does this block always assign n before reading it?
born(n,b)=
 ix=[i,st in b.a,(usesvar(st,n)): i]
 if not len ix: return 1
 st=b.a[ix[0]]
 if st.k=="set" and not usesvar(st.a[1],n): for q in tv st: if q.s==n: return 1
 if len ix>1: return 0
 if st.k=="if": return not usesvar(st.a[0],n) and born(n,st.a[1]) and born(n,st.a[2])
 if st.k=="for":
  for g in st.a[0].a:
   if g.k=="rng" and g.s==n: return 1
   if g.k=="each": for y in g.a[0].a: if y.s==n: return 1
 if st.k=="for" or st.k=="while": return not usesvar(st.a[0],n) and born(n,st.a[1])
 0
