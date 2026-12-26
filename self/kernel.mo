# Kernels: quantifiers and array bodies that only compute with numbers are handed to the lane engine as separate functions.
# This part decides what qualifies, inlines small numeric functions, proves (or checks once, in front) that every index is in range, and
# connects parameters.  Everything else, and everything the engine finds unprofitable, stays in the ordinary scalar code.
use lane
struct Rr i lo hi inc
struct Ck n d lo hi
cSC={"":Vt(0,0,0)}
cSN=nos()
cAN=nos()
cCK=[Ck("",0,LB,LB)]
cN=0
cLO={"":""}
cRG={"":Rr(MAIN,LB,LB,0)}
cSELF=""
cDIR={"":""}
xKN=0
OKFN=set "sqrt abs float int floor ones"
stop()=
 global xBAD
 xBAD=1
 num(0,0)
nn(i)=num(i,0)
kn(k,s,a)=nd(k,s,a,0)
freshn(n)=
 global cN
 cN+=1
 j=n.find(".")
 "{j<0?n:n[:j]}.k{cN}"
isnumt(i,x)=
 if not x.id in i.ty: return 0
 k=tyi(i,x).k
 k=="i" or k=="f"
unbox(r)=r.k=="block"?r.a[0].a:[kn("expr","",[L [r]])]
blk1(l)=kn("block","",[L l])
kset(n,v)=kn("set","",[L [S n],L [v]])
cscal(i,n)=
 j="." in n or i==MAIN or n in i.f.loc?i:MAIN
 k=vk(i,n)
 if k in CONST: return nn CONST[k]
 if i!=GI and n in i.f.loc: return stop()
 if not n in j.vars: return stop()
 c=F j.vars[n]
 if c.k!="i" and c.k!="f": return stop()
 if not n in cSC: cSN.push(n)
 cSC[n]=c.k=="f"?Vt(1,0,0):c.b<63?Vt(0,0,(1<<c.b)-1):Vt(0,IMIN,IMAX)
 var(n,0)
# name of an array operand; it must be a plain variable from outside the kernel
carr(i,x)=
 if x.k!="var" or x.s in cLO:
  _=stop()
  return ""
 n=x.s
 k=vk(i,n)
 if i!=GI and n in i.f.loc:
  _=stop()
  return ""
 if n in GA: return n
 c=tyi(i,x)
 z=[-1]
 ec=I 8
 d=""
 if k in DIR:
  z=copy DIR[k].z
  ec=F DIR[k].ec
  d=k
 elif c.k=="L" or c.k=="X":
  ec=F c.a[0]
  if ec.k!="i" and ec.k!="f":
   _=stop()
   return ""
  if c.k=="X": z=[-1,-1]
 elif c.k!="S":
  _=stop()
  return ""
 t=stt ec
 if t=="float" or t=="i32" and ec.b>31 or ec.fix=="i32":
  _=stop()
  return ""
 cAN.push(n)
 GA[n]=garr(n,z,d,str len cAN,ec,ec.b)
 n
garr(n,z,d,nm,ec,b)=
 t=stt ec
 f=t=="double"
 w=stz ec
 Ga(n,z,d,nm,t,f?64:w*8,not f and stx ec=="zext" and w<4,f,f or ec.b<63?0:IMIN,f?0:ec.b<63?(1<<b)-1:IMAX)
cex(i,e)=
 if xBAD: return nn 0
 k=e.k
 if k=="num": return e
 if k=="var":
  if e.s in cLO: return var(cLO[e.s],0)
  return isvar(i,e.s)?cscal(i,e.s):stop()
 if k=="bin":
  if e.s=="in" or not isnumt(i,e.a[1]) or not isnumt(i,e.a[2]): return stop()
  l=cex(i,e.a[1])
  return kn("bin",e.s,[nil,l,cex(i,e.a[2])])
 if k=="un": return kn("un",e.s,[nil,cex(i,e.a[1])])
 if k=="cond":
  c=cex(i,e.a[0])
  l=cunder(i,e.a[0],1,e.a[1])
  return kn("cond","",[c,l,cunder(i,e.a[0],0,e.a[2])])
 if k=="nary": return kn("nary",e.s,[nil,L [x in e.a[1].a: cex(i,x)]])
 if k=="dim": return cdim(carr(i,e.a[0]),e.i)
 if k=="idx":
  a=e.a[0]
  if not a.id in i.ty: return stop()
  t=tyi(i,a).k
  if t!="L" and t!="X" and t!="S": return stop()
  if cSELF!="" and a.k=="var" and a.s==cSELF: return kn("idx","",[var("$last",0),L [x in e.a[1].a: cex(i,x)]])
  n=carr(i,a)
  if xBAD: return nn 0
  l_=e.a[1].a
  if len l_!=len GA[n].dims: return stop()
  for d,x in l_: ccheck(i,n,d,x)
  return kn("idx","",[var(n,0),L [x in l_: cex(i,x)]])
 if k=="call":
  if e.id in i.calls: return cinl(i,e)
  as_=e.a[1].a
  if e.s=="len" and len as_==1: return cdim(carr(i,as_[0]),0)
  if not e.s in OKFN or len as_!=1: return stop()
  return kn("fn",e.s,[nil,cex(i,as_[0])])
 if k=="block": return cblock(i,e.a[0].a,e.a[1])
 if k=="red":
  if e.s=="sort": return stop()
  global cLO
  sv=copy cLO
  gs=cgens(i,e.a[1].a)
  b=cbody(i,e.a[1].a,e.a[2])
  cLO=sv
  return cred(e.s,gs,b)
 if k=="redarr" and e.s!="argmax" and e.s!="argmin":
  n=carr(i,e.a[1])
  u=freshn "e"
  return kn("red",e.s,[nil,L [kn("each","",[L [S u],var(n,0)])],var(u,0)])
 stop()
cdim(n,d)=
 r=kn("dim","",[var(n,0)])
 r.i=d
 r
iszn(x,v)=x.k=="num" and x.f==float v
# loop variables starting at 0 that must be at least 1 when condition e is true (yes) or false
cpos(e,yes,r)=
 k=e.k
 if k=="var": if yes: r[e.s]=1
 if k=="un" and e.s=="not": _=cpos(e.a[1],not yes,r)
 if k!="bin": return r
 o=e.s
 x=e.a[1]
 y=e.a[2]
 if yes and (o=="*" or o=="and") or not yes and o=="or":
  _=cpos(x,yes,r)
  return cpos(y,yes,r)
 if yes and ((o==">" or o=="!=") and iszn(y,0) or o==">=" and iszn(y,1)) or not yes and ((o=="==" or o=="<=") and iszn(y,0) or o=="<" and iszn(y,1)): return cpos(x,1,r)
 if yes and ((o=="<" or o=="!=") and iszn(x,0) or o=="<=" and iszn(x,1)) or not yes and o=="==" and iszn(x,0): return cpos(y,1,r)
 r
# convert e knowing that condition c holds or not
cunder(i,c,yes,e)=
 sv=copy cRG
 for n in cpos(c,yes,{"":1}): if n in cRG:
  r=cRG[n]
  if r.i!=nil: if r.lo.k=="num" and iszn(r.lo,0): cRG[n]=Rr(r.i,nn 1,r.hi,r.inc)
 q=cex(i,e)
 for n,r in sv: if n in cRG: if cRG[n].i!=nil: cRG[n]=r
 q
# variables a fragment assigns
cset(b)=
 r={"":1}
 for n in walk b:
  if n.k=="set": for t in n.a[0].a: if t.k=="var": r[t.s]=1
  if n.k=="aug": if n.a[0].k=="var": r[n.a[0].s]=1
 r
# quantifier body; a loop variable that the body changes is copied first
cbody(i,gs,b)=
 asg=cset b
 pre=[LB][:0]
 for g in gs: if g.k=="rng" and g.s in asg:
  u=freshn g.s
  pre.push(kset(u,var(cLO[g.s],0)))
  cLO[g.s]=u
  cRG[g.s]=Rr(nil,LB,LB,0)
 r=cex(i,b)
 len pre?blk1(pre+unbox r):r
cred(k,gs,b)=
 rg=[g in gs,g.k!="if": g]
 if (k=="any" or k=="all") and len rg==1: if rg[0].k=="rng" and gs[0].k!="if":      # early exit search as a while loop, so that lanes can be recycled
  g=rg[0]
  h=freshn "h"
  c=b
  for q in rev gs: if q.k=="if": c=k=="any"?kn("bin","and",[nil,q.a[0],c]):kn("bin","or",[nil,kn("un","not",[nil,q.a[0]]),c])
  go=k=="any"?kn("un","not",[nil,c]):c
  more=kn("bin",g.i?"<=":"<",[nil,var(g.s,0),var(h,0)])
  z=kn("bound","",[g.a[2]])
  z.i=g.i
  w=kn("while","",[kn("bin","and",[nil,more,go]),L [kset(g.s,kn("bin","+",[nil,var(g.s,0),g.a[3]]))]])
  return blk1 [kset(g.s,g.a[1]),kset(h,z),w,kn("expr","",[L [k=="any"?more:kn("un","not",[nil,more])]])]
 kn("red",k,[nil,L gs,b])
cgens(i,gs)=
 r=[LB][:0]
 for g in gs:
  if xBAD: return r
  if g.k=="if":
   r.push(kn("if","",[cex(i,g.a[0])]))
   continue
  if g.k!="rng" or g.a[3]!=nil:
   _=stop()
   return r
  lo=cex(i,g.a[1])
  hi=cex(i,g.a[2])
  u=freshn g.s
  cRG[g.s]=Rr(i,g.a[1],g.a[2],g.i)
  cLO[g.s]=u
  r.push(rng(u,lo,hi,nn 1,g.i,0))
 r
cblock(i,b,v)=
 r=cstmts(i,b)
 r.push(kn("expr","",[L [cex(i,v)]]))
 while (last r).a[0].a[0].k=="block": r=r[:-1]+(last r).a[0].a[0].a[0].a
 len r==1?r[0].a[0].a[0]:blk1 r
cstmts(i,b)=
 r=[LB][:0]
 for x in b:
  if xBAD: return r
  k=x.k
  if k=="set":
   ts=x.a[0].a
   if (any t in ts: t.k!="var") or len ts!=len x.a[1].a:
    _=stop()
    return r
   vs_=[v in x.a[1].a: cex(i,v)]
   ns=[LB][:0]
   for t in ts:
    if not t.s in cLO: cLO[t.s]=freshn t.s
    ns.push(S cLO[t.s])
   r.push(kn("set","",[L ns,L vs_]))
  elif k=="aug":
   t=x.a[0]
   if t.k!="var" or not t.s in cLO:
    _=stop()
    return r
   n=cLO[t.s]
   r.push(kset(n,kn("bin",x.s,[nil,var(n,0),cex(i,x.a[2])])))
  elif k=="while":
   c=cex(i,x.a[0])
   r.push(kn("while","",[c,L cstmts(i,x.a[1].a)]))
  elif k=="if":
   c=cex(i,x.a[0])
   p=cstmts(i,x.a[1].a)
   r.push(kn("if","",[c,L p,L cstmts(i,x.a[2].a)]))
  else: _=stop()
 r
cinl(i,e)=
 global cLO,cRG
 c=i.calls[e.id]
 b=c.f.body
 if greaches(c,c) or len walk L b>150 or not len b: return stop()
 t=last b
 if t.k!="return": return stop()
 if t.a[0]==nil or (any n in walk L b[:-1]: n.k=="return"): return stop()
 k=F(c.ret).k
 if k!="i" and k!="f": return stop()
 sv=copy cLO
 sr=copy cRG
 pre=[LB][:0]
 nw={"":""}
 for j,x in e.a[1].a:
  q=F(c.ps[j]).k
  if q!="i" and q!="f": return stop()
  u=freshn c.f.ps[j]
  pre.push(kset(u,cex(i,x)))
  nw[c.f.ps[j]]=u
 cLO=nw
 r=cblock(c,b[:-1],t.a[0])
 cLO=sv
 cRG=sr
 blk1(pre+unbox r)
# --- index ranges
ccheck(i,n,d,x)=
 if x.k=="var" and x.s in cRG:
  q=cRG[x.s]
  if q.i!=nil:
   h=q.hi
   if h.k=="dim" and h.a[0].k=="var" and h.a[0].s==n and h.i==d and not q.inc and q.lo.k=="num" and q.lo.f>=0.: return
 if x.k=="num" and x.s!="f" and x.i<0:
  cCK.push(Ck(n,d,nn(-x.i-1),nn(-x.i-1)))
  return
 lo,hi=civl(i,x)
 cCK.push(Ck(n,d,lo,hi))
# smallest and largest value of an index expression as expressions evaluated outside the kernel
civl(i,x)=
 if xBAD: return x,x
 k=x.k
 if k=="num": return x,x
 if k=="var":
  if x.s in cRG:
   r=cRG[x.s]
   if r.i==nil: return stop(),x
   l=(civl(r.i,r.lo))[0]
   h=(civl(r.i,r.hi))[1]
   return l,r.inc?h:bin("-",h,nn 1,x.ln)
  if x.s in cLO or not x.id in i.ty: return stop(),x
  if tyi(i,x).k!="i": return stop(),x
  return x,x
 if k=="dim": return x,x
 if k=="call" and x.s=="len": if x.a[1].a[0].k=="var" and not x.a[1].a[0].s in cLO: return x,x
 if k=="bin":
  o=x.s
  a,b=civl(i,x.a[1])
  c,d=civl(i,x.a[2])
  if o=="%": return nn 0,bin("-",d,nn 1,x.ln)
  if o=="+": return bin("+",a,c,x.ln),bin("+",b,d,x.ln)
  if o=="-": return bin("-",a,d,x.ln),bin("-",b,c,x.ln)
  if (o=="*" or o=="//") and x.a[2].k=="num" and x.a[2].f>0.: return bin(o,a,x.a[2],x.ln),bin(o,b,x.a[2],x.ln)
 stop(),x
ctype(e)=
 GI.ty[e.id]=I 63
 for x in e.a: if x!=nil: if x.k!="[" and x.k!="$" and not x.id in GI.ty: ctype x
# --- the engine for one function
kreset(node)=
 global xVT,xLN,xLW,xTH,xWF,xRD,xWR,xTI,xMT
 xVT={"":Vt(0,0,0)}
 xLN={"":Rn(0,0)}
 xLW=32
 xWF=0
 xRD=0
 xWR=""
 xTI={"":1}
 xMT=not NOTILE
 xTH=[0,1,-1,127,-128,255,32767,-32768,65535,(1<<31)-1,-(1<<31),IMIN,IMAX]
 for n in walk node: if n.k=="num" and n.s!="f":
  if n.i!=IMIN: xTH.push(n.i-1)
  xTH.push(n.i)
  if n.i!=IMAX: xTH.push(n.i+1)
 for n in cSN: xVT[n]=copy2 cSC[n]
copy2(v)=Vt(v.f,v.lo,v.hi)
# one round: returns the function's text and its result type
kround(name,node,out)=
 global xGL,xGN,xDC,xMD,TN,ALLN,ALLT,OUT,xCU,xBI,xW,xMK,xVS,xGR,xLA,xNF,xIN,xWM,xCS,BLK,xRC,xPD
 xGL=nos()
 xGN={"":1}
 xDC={"":""}
 xMD=nos()
 TN=0
 ALLN=nos()
 ALLT={}
 OUT=nos()
 xCU={"":Rn(0,0)}
 xBI={"":qz()}
 xW=0
 xMK=""
 xVS={"":1}
 xGR=-1
 xLA=0
 xNF={"":1}
 xIN=0
 xWM=0
 xPD=0
 xCS=[ki 0][:0]
 BLK="entry"
 xRC=0
 ps=nos()
 for j,n in cSN:
  q=cSC[n]
  ps.push("{q.f?"double":"i64"} %s{j}")
  kstore(n,q.f?q0("f","%s{j}",64,0,0,0):q0("i","%s{j}",64,0,q.lo,q.hi))
 for n in cAN:
  g=GA[n]
  ps.push("ptr noundef %p."+g.n)
  for d,z in g.dims: if z<0: ps.push("i64 %d.{g.n}.{d}")
 rt="void"
 if out=="$out":
  kcomp node
  em "ret void"
 else:
  r=out=="rec"?krec node:kx(node,8)
  rt=r.k=="f"?"double":"i64"
  em("ret {rt} {r.k=="f"?ktof(r,r.v):ks(r,64)}")
 al=[k in ALLN: "  {k} = alloca {ALLT[k]}, align {ALLT[k][0]==60 or ALLT[k][0]==91?64:8}"]
 (["define internal {oCC} {rt} @{name}({ps.join(", ")}) noinline #0 \{","start:"]+al+["  br label %entry","entry:"]+OUT+["\}"]).join("\n"),rt
# would the lane engine do something the scalar path cannot?
kprof(node,out)=
 _=kround("probe",node,out)
 if xBAD: return 0
 if out=="rec": return 1
 if node.k=="red": return node.s!="any" and node.s!="all" and kuse(node.a[1].a,node.a[2])
 gs=node.a[0].a
 body=node.a[1]
 dv=[g in gs: ktrip g]
 if ktileable(gs,body,dv): return 1
 if kuse(gs,body): return 1
 if not narrow1 body or not narrow2 body: return 0
 if not (ktrip last gs).cc: return 0
 any n in walk body: n.k=="red" or n.k=="bin" and n.s=="%"
kgen(name,node,out)=
 global xCH,xRD
 t=""
 rt=""
 for r<70:
  xRD=r
  xCH=0
  t,rt=kround(name,node,out)
  if xBAD or not xCH: return t,rt
 _=stop()
 t,rt
# numbers of metadata nodes moved up by d; strict: only where a node is used
relab(s,d,strict)=
 r=nos()
 p=""
 for i,x in s.split("!"):
  if i and len x: if x[0]>=48 and x[0]<=57 and (not strict or p.ends(" ") or p.ends(",") or p.ends("(")):
   j=0
   while j<len x and x[j]>=48 and x[j]<=57: j+=1
   r.push("{int x[:j]+d}"+x[j:])
   p=x
   continue
  r.push(x)
  p=x
 r.join("!")
near(q,v)=
 if q.k=="var" and q.s==v: return 0
 if q.k=="bin" and q.s=="-" and iszn(q.a[2],1): if q.a[1].k=="var" and q.a[1].s==v: return 1
 9
# Emit e as a kernel.  h: list handle, ptr: raw buffer of the result, rec: name of a table of which only the last cell is read.
# Returns 0: not possible, 1: done (value in KV), 2: done, the ordinary code must follow at the current place and end at FALLB, 3: the same, blocked loops
kernel(e,h,ptr,rec)=
 global cSC,cSN,cAN,cCK,cN,cLO,cRG,cSELF,GA,xBAD
 if oSM or oVB<16 or NOKERN: return 0
 if rec=="":
  ok_=any n in walk L e.a: n.k=="while" or n.k=="red" or n.k=="redarr"
  if not ok_ and e.k=="comp": ok_=any n in walk e.a[1]: n.k=="bin" and n.s=="%"
  if not ok_: return 0
 if work e<1<<15 and not len LOOPS and not GI.hot: return 0                 # runs once and is over in microseconds: not worth the code
 cSC={"":Vt(0,0,0)}
 cSN=nos()
 cAN=nos()
 cCK=[Ck("",0,LB,LB)][:0]
 cN=0
 cLO={}
 cRG={}
 cSELF=rec
 GA={"":Ga("",[0],"","","",0,0,0,0,0)}
 xBAD=0
 node=e
 out=""
 if e.k=="red":
  if e.s=="any" or e.s=="all": return 0
  node=cex(GI,e)
  if xBAD or node.k!="red": return 0
  if e.s=="min" or e.s=="max" or e.s=="argmin" or e.s=="argmax":            # empty ranges must be reported by the scalar path
   for x in e.a[1].a: if x.k=="if": return 0
   for x in e.a[1].a:
    a_=(civl(GI,x.a[1]))[1]
    b_=(civl(GI,x.a[2]))[0]
    cCK.push(Ck("",0,nn 0,bin("-",x.i?b_:bin("-",b_,nn 1,0),a_,0)))
 else:
  gs=e.a[0].a
  if rec!="":
   if len gs!=2: return 0
   for x in gs: if x.k!="rng" or x.a[3]!=nil or not iszn(x.a[1],0): return 0
   for n in walk e.a[1]: if n.k=="idx": if n.a[0].k=="var" and n.a[0].s==rec:
    ix=n.a[1].a
    if len ix!=2: return 0
    o=near(ix[0],gs[0].s)*2+near(ix[1],gs[1].s)
    if o<1 or o>3: return 0
   for x in gs: cCK.push(Ck("",0,nn 0,x.i?x.a[2]:bin("-",x.a[2],nn 1,0)))
  if (any x in gs: x.k=="if"): return 0
  g2=cgens(GI,gs)
  b=cbody(GI,gs,e.a[1])
  node=kn("comp","",[L g2,b])
  out=rec!=""?"rec":"$out"
  if xBAD: return 0
  if rec=="":
   ec=F(gty(e).a[0])
   if stt ec=="float": return 0
   GA["$out"]=garr("$out",[_ in gs: -1],"","out",ec,max(ec.b,1))
   if ec.k=="f": GA["$out"].hi=1
   cAN.push("$out")
 # the engine has its own function under construction
 s1=OUT
 s2=TN
 s3=BLK
 s4=ALLN
 s5=ALLT
 kreset node
 ok_=kprof(node,out)
 tl=xTI
 t=""
 rt=""
 name="k.{xKN}"
 if ok_ and not xBAD:
  if e.k=="comp" and len tl>1: for j,y in node.a[0].a: if y.s in tl:        # blocked loops need at least 64 rows and columns
   x=e.a[0].a[j]
   cCK.push(Ck("",0,nn 0,bin("-",bin("-",x.a[2],x.a[1],0),nn 64,0)))
  kreset node
  t,rt=kgen(name,node,out)
 restore(s1,s2,s3,s4,s5)
 if not ok_ or xBAD:
  xBAD=0
  return 0
 kemit(e,h,ptr,rec,t,rt,name,len tl>1 and rec=="" and e.k=="comp")
restore(a,b,c,d,e)=
 global OUT,TN,BLK,ALLN,ALLT
 OUT=a
 TN=b
 BLK=c
 ALLN=d
 ALLT=e
cand1(ok,c)=ok==""?c:op("and i1 {ok}, {c}")
kemit(e,h,ptr,rec,t,rt,name,tl)=
 global xKN,HEAP,KV,FALLB,NOKERN
 # conditions that cannot be decided now are evaluated once before the kernel
 cs=[Ck("",0,LB,LB)][:0]
 for k in cCK:
  a=ceval(GI,k.lo)
  b=ceval(GI,k.hi)
  if k.n=="":
   if b==NO: cs.push(Ck("",k.d,nil,k.hi))
   elif b<0: return 0
   continue
  z=GA[k.n].dims[k.d]
  if a!=NO and a<0 or b!=NO and z>=0 and b>=z: return 0
  if a==NO or b==NO or z<0: cs.push(Ck(k.n,k.d,a==NO?k.lo:nil,b==NO or z<0?k.hi:nil))
 if len cs>24: return 0
 md_=xMD
 gl=xGL
 dc=xDC
 ar_=GA
 vs_=nos()
 for n in cSN:
  v=getvar n
  vs_.push(cSC[n].f?"double {conv(v,FL())}":"i64 {i64 v}")
 mt={"":nos()}
 for n in cAN:
  q=ar_[n]
  p=ptr
  dm=nos()
  if n=="$out":
   if ptr!="": dm=[x in DIRDIMS: str x]
   else:
    p=addr(hdr(h,0),0)
    dm=[hlen h]
    if len q.dims==2: dm.push(hwid h)
  elif q.dir!="":
   p=dirptr q.dir
   dm=[x in q.dims: str x]
  else:
   v=getvar n
   if v.k=="S":
    p=op("getelementptr i8, ptr @H, i64 {op("and i64 {v.r}, 34359738367")}")
    dm=[op("lshr i64 {v.r}, 35")]
   else:
    p=addr(hdr(v.r,0),0)
    dm=[hlen v.r]
    if len q.dims==2: dm.push(hwid v.r)
  mt[n]=dm
  vs_.push("ptr {p}")
  for d,x in dm: if q.dims[d]<0: vs_.push("i64 {x}")
 ok=""
 for k in cs:
  if k.lo!=nil:
   ctype k.lo
   ok=cand1(ok,op("icmp sge i64 {i64 ex k.lo}, 0"))
  if k.hi!=nil:
   ctype k.hi
   r=i64 ex k.hi
   ok=cand1(ok,op(k.n==""?"icmp sge i64 {r}, 0":"icmp slt i64 {r}, {mt[k.n][k.d]}"))
 base=len MD
 for l in md_: MD.push(relab(l,base,0))
 xKN+=1
 FUNS.push(relab(t,base,1))
 for l in gl: if not l in GLOB: GLOB.push(l)
 for n,l in dc: if n!="":
  if not n in DECL: DECL[n]=l
  if n.starts("rt_"): HEAP=1
 cl="call {oCC} {rt} @{name}({vs_.join(", ")})"
 if ok=="":
  if rt=="void": em cl
  else: KV=rt=="double"?vf op cl:vi op cl
  return 1
 A=lab()
 B=lab()
 E=lab()
 em("br i1 {ok}, label %{A}, label %{B}, !prof !{likely "likely"}")
 lbl A
 if rt=="void":
  em cl
  jmp E
  lbl B
  FALLB=E
  return tl?3:2
 p=slot rt
 em("store {rt} {op cl}, ptr {p}")
 jmp E
 lbl B
 NOKERN+=1
 v=rec!=""?rectable e:gred e
 NOKERN-=1
 em("store {rt} {conv(v,rt=="double"?FL():I 63)}, ptr {p}")
 jmp E
 lbl E
 r_=op("load {rt}, ptr {p}")
 KV=rt=="double"?vf r_:vi r_
 1
