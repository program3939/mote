# code generation: expressions, output, quantifiers, calls
use flow
CMPI={"==":"eq","!=":"ne","<":"slt","<=":"sle",">":"sgt",">=":"sge"}
CMPF={"==":"oeq","!=":"une","<":"olt","<=":"ole",">":"ogt",">=":"oge"}
KV=ci 0
FALLB=""
NOTILE=0
# list, address, element type, with bounds check
gelem(e)=
 x=e.a[0]
 ix=e.a[1].a
 if isdir x:
  k=vk(GI,x.s)
  z=DIR[k].z
  q=[d,y in ix: checked(e,"",y,x.s,d,str z[d])]
  if len q!=len z: bad(e,"{len z} indices needed")
  p=len q==1?q[0]:op("add nsw i64 {op("mul nsw i64 {q[0]}, {z[1]}")}, {q[1]}")
  return "",dirat(k,p,""),DIR[k].ec
 b=ex x
 c=F b.t
 h=b.r
 nm=x.k=="var"?x.s:""
 if c.k=="X":
  i=checked(e,h,ix[0],nm,0,"")
  w=hwid h
  j=checked(e,h,ix[1],nm,1,w)
  d0=hdr(h,0)
  o=op("add nsw i64 {op("mul nsw i64 {i}, {w}")}, {j}")
  return h,gat(d0,o,c.a[0]),c.a[0]
 p=""
 ec=c
 for d,q in ix:
  i=checked(e,h,q,d==0?nm:"",0,"")
  ec=c.a[0]
  p=gat(hdr(h,0),i,ec)
  if d<len ix-1:
   h=loadp(p,ec).r
   c=F ec
 h,p,ec
proven(nm,d,q)=
 for k in SAFE: if k.a==nm and k.d==d:
  m,c=offset(q,k.n)
  if m==k.m and c==k.c: return 1
 0
# index operand, checked against the length ln ("": length of list h)
checked(e,h,q,nm,d,ln)=
 if q.k=="num" and q.i<0:
  n=ln==""?hlen h:ln
  guard(op("icmp uge i64 {n}, {-q.i}"),e,0)
  return op("sub i64 {n}, {-q.i}")
 i=i64 ex q
 if nm!="" and proven(nm,d,q): return i
 guard(op("icmp ult i64 {i}, {ln==""?hlen h:ln}"),e,0)
 i
# --- output
shw(es,nl)=
 ps=nolist()
 for j,x in es:
  if j: ps.push(S " ")
  if x.k=="fmt": for y in x.a[0].a: ps.push(y)
  elif x.k=="str": ps.push(S x.s)
  else: ps.push(L [x,S ""])
 if len es==1 and es[0].k=="call":
  k=gty(es[0]).k
  if nl and (k=="V" or k=="") or es[0].s=="pop" and not es[0].id in GI.calls:
   _=ex es[0]
   return
 if nl: ps.push(S "\n")
 gwrite ps
wflush(b)=
 if len b==1: cv("rt_char",["i32 {b[0]}"])
 elif len b: cv("rt_puts",["i64 {lit b}"])
# evaluate first, then write
gwrite(ps)=
 vs_=[p in ps: p.k=="$"?cstr0 p.s:ex p.a[0]]
 b=""
 for j,p in ps:
  v=vs_[j]
  sp=p.k=="$"?"":p.a[1].s
  if v.k=="S" and v.c and sp=="":
   b+=v.cs
   continue
  wflush b
  b=""
  gfmt(v,sp)
 wflush b
cstr0(s)=V("S","",nil,3,0,0.,s)
gfmt(v,spec)=
 if spec=="q":
  if v.k=="S":
   cv("rt_quote",["i64 {v.r}"])
   return
  spec=""
 if spec!="":
  base=10
  lf=spec[0]=='<'
  rt=spec[0]=='>'
  while len spec and spec[0] in "<>^": spec=spec[1:]
  fill=32
  if len spec: if spec[-1] in "xXbde":
   ch=spec[-1]
   base=ch=='x'?16:ch=='X'?17:ch=='b'?2:10
   spec=spec[:len spec-1]
  dt=spec.find(".")
  ws=dt<0?spec:spec[:dt]
  p=dt<0?"":spec[dt+1:]
  if len ws>1 and ws[0]=='0': fill=48
  w=ws==""?0:int ws
  if isn v and p!="": v=vf(conv(v,FL()))
  if v.k=="f":
   if p!="": cv("rt_fix",["double {v.r}","i64 {int p}","i64 {w}"])
   elif w:
    cv("rt_sbegin",nos())
    cv("rt_flt",["double {v.r}"])
    cv("rt_strw",["i64 "+call("i64","rt_send",nos()),"i64 {w}","i32 {lf}"])
   else: cv("rt_flt",["double {v.r}"])
   return
  if isn v:
   if lf:
    cv("rt_sbegin",nos())
    cv("rt_num",["i64 {i64 v}"])
    cv("rt_strw",["i64 "+call("i64","rt_send",nos()),"i64 {w}","i32 1"])
   else: cv("rt_numw",["i64 {i64 v}","i64 {w}","i32 {fill}","i32 {base}"])
   return
  if v.k!="S": fail "format specification needs a number or string"
  cv("rt_strw",["i64 {v.r}","i64 {w}","i32 {int(not rt)}"])
  return
 if isn v:
  cv("rt_num",["i64 {i64 v}"])
  return
 if v.k=="f":
  cv("rt_flt",["double {v.r}"])
  return
 if v.k=="S":
  cv("rt_puts",["i64 {v.r}"])
  return
 c=F v.t
 if v.k=="T":
  for j,x in c.a:
   if c.n!="" and (F(x).k in REFN or F(x).k==""): continue
   if j: cv("rt_char",["i32 32"])
   gfmt(val(op("extractvalue {lt c} {v.r}, {j}"),x),"")
 elif c.k=="L":
  ec=F c.a[0]
  f=frb("0",hlen v.r,"1",0)
  sep(f.i,ec.k=="L" or ec.k=="T" and ec.n==""?10:32)
  gfmt(loadp(gat(hdr(v.r,0),f.i,ec),ec),"")
  fre f
 elif c.k=="X":
  w_=hwid v.r
  f=frb("0",hlen v.r,"1",0)
  sep(f.i,10)
  g=frb("0",w_,"1",0)
  sep(g.i,32)
  d=hdr(v.r,0)
  gfmt(loadp(gat(d,op("add i64 {op("mul i64 {f.i}, {w_}")}, {g.i}"),c.a[0]),c.a[0]),"")
  fre g
  fre f
 elif c.k=="M":
  s=esb(v.r,c)
  sep(s.n,10)
  gfmt(loadv(s.q,c.a[0],koff c.a[0]),"")
  cv("rt_char",["i32 32"])
  gfmt(loadv(s.q,c.a[1],kwords c.a[0]),"")
  ese s
 elif c.k=="R":
  for j,n in FORD[c.n]:
   x=FIELDS[c.n][n]
   if F(x).k in REFN or F(x).k=="": continue
   if j: cv("rt_char",["i32 32"])
   gfmt(val(rawfield(v.r,c.n,n),x),"")
 else: fail("cannot print a {show c}")
rawfield(h,st,n)=
 c=F FIELDS[st][n]
 d=layout st
 r=op("load {stt c}, ptr {addr(h,d[n])}, align {c.k=="T"?4:stz c}{tag "{st}.{n}"}")
 x=stx c
 x!=""?op("{x} {stt c} {r} to {lt c}"):r
sep(i,ch)=
 A=lab()
 B=lab()
 br(op("icmp ne i64 {i}, 0"),A,B)
 lbl A
 cv("rt_char",["i32 {ch}"])
 jmp B
 lbl B
# --- expressions
ex(e)=
 k=e.k
 a=e.a
 if k=="num": return e.s=="f"?V("f",hexfl e.f,FL(),2,0,e.f,""):ci e.i
 if k=="str": return cstr e.s
 if k=="nil": return V("h","0",gty e,1,0,0.,"")
 if k=="var": return gvar(GI,e.s)?getvar e.s:gpseudo e
 if k=="fmt":
  vs_=[p in a[0].a: p.k=="$"?cstr0 "":ex p.a[0]]
  cv("rt_sbegin",nos())
  for j,p in a[0].a:
   if p.k=="$": cv("rt_puts",["i64 {lit p.s}"])
   else: gfmt(vs_[j],p.a[1].s)
  return vs call("i64","rt_send",nos())
 if k=="bin":
  o=e.s
  if o=="and" or o=="or": return logic(o,a[1],a[2])
  l=ex a[1]
  r=ex a[2]
  if o=="in": return contains(e,l,r)
  if o in CMPI: return gcmp(o,l,r)
  return ari(o,l,r,a[1],a[2],e,"")
 if k=="un":
  v=ex a[1]
  if e.s=="not": return v.c?cb(not ctrue v):vb op("xor i1 {b1 v}, true")
  if v.k=="f": return vf op("fneg double {v.r}")
  return vi(e.s=="-"?op("sub nsw i64 0, {i64 v}"):op("xor i64 {i64 v}, -1"))
 if k=="cond":
  c=ex a[0]
  t=gty e
  if c.c: return ex(ctrue c?a[1]:a[2])
  if cheap a[1] and cheap a[2] and (t.k=="i" or t.k=="f"):
   q=b1 c
   x=conv(ex a[1],t)
   y=conv(ex a[2],t)
   return val(op("select i1 {q}, {lt t} {x}, {lt t} {y}"),t)
  p=slot lt t
  A=lab()
  B=lab()
  E=lab()
  br(b1 c,A,B)
  sb=copy BIND
  for j<2:
   lbl(j?B:A)
   em("store {lt t} {conv(ex a[j+1],t)}, ptr {p}")
   merge sb
   jmp E
  lbl E
  return val(op("load {lt t}, ptr {p}"),t)
 if k=="tup":
  t=gty e
  r_="undef"
  vs_=[x in a[0].a: ex x]
  for j,v in vs_: r_=op("insertvalue {lt t} {r_}, {lt t.a[j]} {conv(v,t.a[j])}, {j}")
  return mv("T",r_,t)
 if k=="lit":
  t=gty e
  ec=F t.a[0]
  vs_=[x in a[0].a: ex x]
  z=stz ec
  h=call("i32","rt_list",["i64 {len vs_}","i64 {z}"])
  if len vs_:
   allc=len vs_>8
   for v in vs_: if not v.c or v.k!="i" and v.k!="f": allc=0
   if allc:
    n="@c.{len GLOB}"
    GLOB.push("{n} = private unnamed_addr constant [{len vs_} x {stt ec}] ["+[v in vs_: stt ec+" "+(ec.k=="f"?flc v:v.c==1?str v.ci:str int v.cf)].join(", ")+"], align 16")
    _=call("ptr","memcpy",["ptr {addr(hdr(h,0),0)}","ptr {n}","i64 {len vs_*z}"])
   else:
    p=addr(hdr(h,0),0)
    for j,v in vs_:
     q=op("getelementptr i8, ptr {p}, i64 {j*z}")
     storep(q,owned(v,ec),ec)
  return mv("h",h,t)
 if k=="mlit":
  t=gty e
  ec=F t.a[0]
  z=stz ec
  vs_=[V("","",nil,0,0,0.,"")][:0]
  for x in a[0].a: for y in x.a[0].a: vs_.push(ex y)
  h=call("i32","rt_matrix",["i64 {len a[0].a}","i64 {len a[0].a[0].a[0].a}","i64 {z}"])
  p=addr(hdr(h,0),0)
  for j,v in vs_: storep(op("getelementptr i8, ptr {p}, i64 {j*z}"),v,ec)
  return mv("h",h,t)
 if k=="map":
  t=gty e
  h=call("i32","rt_map",["i32 {tid t}"])
  for x in a[0].a:
   ky,kd,es=gkey(t,[x.a[0]])
   v=ex x.a[1]
   q=op("getelementptr i8, ptr @H, i64 {call("i64","rt_mref",["i32 {h}","i64 {ky}","i64 {kd}","i64 {es}"])}")
   storev(q,owned(v,t.a[1]),t.a[1],0)
  return mv("h",h,t)
 if k=="typed":
  t=gty e
  return mv("h",call("i32","rt_zeros",["i64 {i64 ex a[1]}","i64 {stz t.a[0]}"]),t)
 if k=="comp": return gcomp e
 if k=="red":
  if kern(e,"","",""): return KV
  return gred e
 if k=="redarr": return gredarr e
 if k=="nary":
  xs=a[1].a
  r=ex xs[0]
  for x in xs[1:]: r=e.s=="min" or e.s=="max"?pick(e.s,r,ex x):ari(e.s=="sum"?"+":"*",r,ex x,nil,nil,e,"")
  return r
 if k=="block":
  blockl a[0].a
  return ex a[1]
 if k=="dim":
  if isdir a[0]: return ci DIR[vk(GI,a[0].s)].z[e.i]
  v=ex a[0]
  return vib(F(v.t).k=="S"?op("lshr i64 {v.r}, 35"):e.i==0?hlen v.r:hwid v.r,32)
 if k=="fld":
  v=ex a[0]
  c=F v.t
  if gty(a[0]).k=="T":
   j=0
   for i,n in FORD[c.n]: if n==e.s: j=i
   return val(op("extractvalue {lt c} {v.r}, {j}"),c.a[j])
  return val(rawfield(v.r,c.n,e.s),FIELDS[c.n][e.s])
 if k=="slice":
  v=ex a[0]
  lo="0"
  hi="4611686018427387904"
  if a[1]!=nil: lo=i64 ex a[1]
  if a[2]!=nil: hi=i64 ex a[2]
  if v.k=="S": return vs call("i64","rt_ssub",["i64 {v.r}","i64 {lo}","i64 {hi}","i64 {e.ln}"])
  return mv("h",call("i32","rt_sub",["i32 {v.r}","i64 {lo}","i64 {hi}","i64 {stz F(v.t).a[0]}","i64 {e.ln}"]),v.t)
 if k=="idx":
  if a[0].k=="var":
   n=GI.name+"|"+a[0].s
   if n in LASTV: return loadp(LASTV[n],LASTC[n])
  return gidx e
 if k=="call": return gcall e
 bad(e,k)
 VOID()
cheap(e)=
 w=walk e
 if len w>=12: return 0
 for n in w:
  k=n.k
  if k=="bin":
   o=n.s
   if (o=="//" or o=="%" or o=="/" or o=="in" or o=="**") and not (n.a[2].k=="num" and (n.a[2].s=="f"?n.a[2].f!=0.:n.a[2].i!=0)): return 0
  elif k=="var":
   c=gty n
   if c.k!="i" and c.k!="f": return 0
  elif k!="num" and k!="un": return 0
 1
gpseudo(e)=
 c=gty e
 n=e.s
 if n=="arg": return mv("i",call("i64","rt_arg",["i64 {e.ln}"]),c)
 if n=="args": return mv("h",call("i32","rt_args",nos()),c)
 if n=="input": return mv("S",call("i64","rt_input",nos()),c)
 if n=="line": return mv("S",call("i64","rt_line",["i64 {e.ln}"]),c)
 if n=="lines" or n=="words": return mv("h",call("i32","rt_tokens",["i32 {int(n=="lines")}"]),c)
 if n=="ints": return mv("h",call("i32","rt_ints",["i64 {e.ln}"]),c)
 if n=="time": return mv("f",call("double","rt_time",nos()),c)
 if n=="inf": return mv("f","0x7FF0000000000000",c)
 if n!="pi": bad(e,"unknown name {n}")
 mv("f",hexfl pi,c)
logic(o,l,r)=
 a=ex l
 if a.c: return ctrue a==(o=="and")?vb b1 ex r:cb ctrue a
 c=b1 a
 an=o=="and"
 if cheap r:
  b=b1 ex r
  return vb op("select i1 {c}, i1 {an?b:"true"}, i1 {an?"false":b}")
 A=lab()
 B=lab()
 p=slot "i1"
 em "store i1 {c}, ptr {p}"
 br(c,an?A:B,an?B:A)
 lbl A
 sb=copy BIND
 em("store i1 {b1 ex r}, ptr {p}")
 merge sb
 jmp B
 lbl B
 vb op("load i1, ptr {p}")
comp_(v,j)=val(op("extractvalue {lt v.t} {v.r}, {j}"),F(v.t).a[j])
gcmp(o,l,r)=
 eq=o=="==" or o=="!="
 if l.k=="T":
  n=len F(l.t).a
  z="true"
  if not eq:                                 # lexicographic
   if o=="<" or o==">": z="false"
   for i<n:
    j=n-1-i
    x=comp_(l,j)
    y=comp_(r,j)
    q=b1 gcmp("==",x,y)
    z=op("select i1 {q}, i1 {z}, i1 {b1 gcmp(o[:1],x,y)}")
   return vb z
  for j<n:
   x=comp_(l,j)
   y=comp_(r,j)
   z=op("and i1 {z}, {b1 gcmp("==",x,y)}")
  return vb(o=="=="?z:op("xor i1 {z}, true"))
 if l.k=="S":
  if eq:
   q=call("i1","rt_seq",["i64 {l.r}","i64 {r.r}"])
   return vb(o=="=="?q:op("xor i1 {q}, true"))
  return vb op("icmp {CMPI[o]} i64 {call("i64","rt_scmp",["i64 {l.r}","i64 {r.r}"])}, 0")
 if l.k=="h" or r.k=="h": return vb op("icmp {CMPI[o]} i32 {l.r}, {r.r}")
 if l.k=="f" or r.k=="f":
  x_=conv(l,FL())
  return vb op("fcmp {CMPF[o]} double {x_}, {conv(r,FL())}")
 x_=i64 l
 vb op("icmp {CMPI[o]} i64 {x_}, {i64 r}")
FOPS={"+":"fadd","-":"fsub","*":"fmul","/":"fdiv"}
IOPS={"+":"add","-":"sub","*":"mul","&":"and","|":"or","^":"xor"}
small32(v,q)=
 if v.c==1 and v.ci<1<<32: return 1
 if q==nil: return 0
 c=gty q
 c.k=="i" and c.b<=32
ari(o,l,r,le,re,e,fast)=
 if l.k=="S" and o=="+": return vs call("i64","rt_cat",["i64 {l.r}","i64 {r.r}"])
 if l.k=="S" and o=="*": return vs call("i64","rt_srep",["i64 {l.r}","i64 {i64 r}"])
 if l.k=="h" and o=="+": return mv("h",call("i32","rt_cat2",["i32 {l.r}","i32 {r.r}","i64 {stz F(l.t).a[0]}"]),l.t)
 if l.k=="h" and o=="*": return mv("h",call("i32","rt_rep",["i32 {l.r}","i64 {i64 r}","i64 {stz F(l.t).a[0]}"]),l.t)
 ff=l.k=="f" or r.k=="f"
 if l.c==1 and r.c==1 and isn l and isn r and o!="/" and o!="**" and not ((o=="//" or o=="%") and r.ci==0):
  x=l.ci
  y=r.ci
  if o!=">>>" and (o!="<<" and o!=">>" or y>=0 and y<64): return ci(o=="+"?x+y:o=="-"?x-y:o=="*"?x*y:o=="//"?x//y:o=="%"?x%y:o=="&"?x&y:o=="|"?x|y:o=="^"?x^y:o=="<<"?x<<y:x>>y)
 if o=="**":
  hlf=r.c==2 and r.cf==.5
  if hlf: return vf call("double","llvm.sqrt.f64",["double {conv(l,FL())}"])
  if r.c==1 and l.k=="f" and r.ci!=0 and abs(r.ci)<=8:
   q=l.r
   for _<abs(r.ci)-1: q=op("fmul double {q}, {l.r}")
   return vf(r.ci>0?q:op("fdiv double {hexfl 1.}, {q}"))
  if ff or r.c==1 and r.ci<0:
   xs=conv(l,FL())
   return vf call("double","rt_pow",["double {xs}","double {conv(r,FL())}"])
  if r.c==1 and r.ci>=1 and r.ci<=4:
   q=i64 l
   for _<r.ci-1: q=op("mul i64 {q}, {i64 l}")
   return vi q
  if l.c==1 and l.ci==2: return vi op("shl i64 1, {i64 r}")
  return vi call("i64","rt_ipow",["i64 {i64 l}","i64 {i64 r}","i64 {e.ln}"])
 if o=="/" or ff:
  xs=conv(l,FL())
  ys=conv(r,FL())
  if o in FOPS: return vf op("{FOPS[o]} {fast!=""?fast:o=="*" and INSUM?"contract":""} double {xs}, {ys}")
  q=call("double","llvm.floor.f64",["double {op("fdiv double {xs}, {ys}")}"])
  return vf(o=="//"?q:op("fsub double {xs}, {op("fmul double {q}, {ys}")}"))
 xs=i64 l
 ys=i64 r
 if o in IOPS: return vi op("{IOPS[o]} i64 {xs}, {ys}")
 if o=="<<" or o==">>" or o==">>>":
  if not r.c:
   nm=1
   if re!=nil: if nat re and gty(re).b<=6: nm=0
   if nm: ys=op("and i64 {ys}, 63")
  return vi op("{o=="<<"?"shl":o==">>"?"ashr":"lshr"} i64 {xs}, {ys}")
 # // and % round down; natural operands use plain unsigned division
 nl=l.c and l.ci>=0
 if le!=nil: if nat le: nl=1
 nr=r.c and r.ci>0
 if re!=nil: if nat re: nr=1
 dv=o=="//"
 if not r.c: guard(op("icmp ne i64 {ys}, 0"),e,2)
 elif r.ci==0: bad(e,"division by zero")
 if r.c and r.ci>0 and (r.ci&(r.ci-1))==0: return vi(dv?op("ashr i64 {xs}, {bl r.ci-1}"):op("and i64 {xs}, {r.ci-1}"))
 if nl and nr:
  if small32(l,le) and small32(r,re):
   x32=op("trunc i64 {xs} to i32")
   return vi op("zext i32 {op("{dv?"udiv":"urem"} i32 {x32}, {op("trunc i64 {ys} to i32")}")} to i64")
  return vi op("{dv?"udiv":"urem"} i64 {xs}, {ys}")
 m=op("srem i64 {xs}, {ys}")
 if r.c and r.ci>0 or nr: adj=op("icmp slt i64 {m}, 0")
 else:
  z=op("icmp ne i64 {m}, 0")
  adj=op("and i1 {z}, {op("icmp slt i64 {op("xor i64 {m}, {ys}")}, 0")}")
 if not dv: return vi op("add i64 {m}, {op("select i1 {adj}, i64 {ys}, i64 0")}")
 z=op("sdiv i64 {xs}, {ys}")
 vi op("add i64 {z}, {op("sext i1 {adj} to i64")}")
pick(k,a,b)=
 mx=k=="max"
 if a.k=="S":
  c=op("icmp {mx?"sgt":"slt"} i64 {call("i64","rt_scmp",["i64 {a.r}","i64 {b.r}"])}, 0")
  return vs op("select i1 {c}, i64 {a.r}, i64 {b.r}")
 if a.k=="f" or b.k=="f":
  x=conv(a,FL())
  y=conv(b,FL())
  c=op("fcmp nnan nsz {mx?"ogt":"olt"} double {x}, {y}")
  return vf op("select nnan nsz i1 {c}, double {x}, double {y}")
 x=i64 a
 vi call("i64","llvm.s{k}.i64",["i64 {x}","i64 {i64 b}"])
contains(e,l,r)=
 c=F r.t
 if c.k=="M":
  if F(c.a[0]).k=="T": k,kd,es=gkey(c,[e.a[1]])
  else:
   k=l.k!="f"?conv(l,I 63):op("bitcast double {l.r} to i64")
   kd=int(l.k=="S")
   es=kwords c.a[0]+words c.a[1]
  return vb call("i1","rt_mhas",["i32 {r.r}","i64 {k}","i64 {kd}","i64 {es}"])
 if c.k=="S":
  if r.c==3 and r.cs!="" and l.k=="i":
   lo=min(ch in r.cs: ch)
   hi=max(ch in r.cs: ch)
   if hi-lo<64:                              # one byte out of a constant set: bit test
    x=op("sub i64 {i64 l}, {lo}")
    m=0
    for ch in r.cs: m=m|1<<(ch-lo)
    q=op("lshr i64 {m}, {op("and i64 {x}, 63")}")
    z=op("icmp ult i64 {x}, 64")
    return vb op("and i1 {z}, {op("trunc i64 {q} to i1")}")
  if isn l: l=vs call("i64","rt_chr",["i64 {i64 l}"])
  return vb op("icmp sge i64 {call("i64","rt_find",["i64 {r.r}","i64 {l.r}","i64 0"])}, 0")
 ec=F c.a[0]
 p=slot "i1"
 em "store i1 false, ptr {p}"
 E=lab()
 f=frb("0",hlen r.r,"1",0)
 q=gcmp("==",loadp(gat(hdr(r.r,0),f.i,ec),ec),l)
 A=lab()
 br(b1 q,A,f.nx)
 lbl A
 em "store i1 true, ptr {p}"
 jmp E
 dead()
 fre f
 jmp E
 lbl E
 vb op("load i1, ptr {p}")
gidx(e)=
 x=e.a[0]
 ix=e.a[1].a
 c=gty x
 if c.k=="M":
  h=ex x
  k,kd,es=gkey(c,ix)
  return some loadv(op("getelementptr i8, ptr @H, i64 {call("i64","rt_mget",["i32 {h.r}","i64 {k}","i64 {kd}","i64 {es}"])}"),c.a[1],0)
 if c.k=="T":
  v=ex x
  j=ix[0].i%len c.a
  return val(op("extractvalue {lt c} {v.r}, {j}"),c.a[j])
 if c.k=="S": return gchar(e,ex x,ix[0])
 if c.k=="L" and len ix>1:
  d=c
  for _ in ix[1:]: d=F d.a[0]
  if d.k=="S": return gchar(e,gidx nd("idx","",[x,L ix[:len ix-1]],e.ln),last ix)
 h_,p,ec=gelem e
 loadp(p,ec)
# a missing list or map reads as an empty one
some(v)=
 k=v.k=="h"?F(v.t).k:""
 if k!="L" and k!="M" and k!="X": return v
 DECL["@rt_empty"]="@rt_empty = external constant [4 x i32]"
 z=op("icmp eq i32 {v.r}, 0")
 y=op "lshr i64 ptrtoint (ptr @rt_empty to i64), 3"
 mv("h",op("select i1 {z}, i32 {op("trunc i64 {y} to i32")}, i32 {v.r}"),v.t)
# container x about to be modified; a missing list or map inside a map is created on the way
grown(x)=
 if not (ismap x and (gty(x).k=="L" or gty(x).k=="M")): return ex x
 h,p,c=place x
 r=loadv(p,c,0).r
 q=slot "i32"
 em "store i32 {r}, ptr {q}"
 A=lab()
 B=lab()
 br(op("icmp eq i32 {r}, 0"),A,B)
 lbl A
 n=mv("h",F(c).k=="M"?call("i32","rt_map",["i32 {tid c}"]):call("i32","rt_list",["i64 0","i64 {stz F(c).a[0]}"]),c)
 _=into(h,n,c,owner x)
 storev(p,n,c,0)
 em "store i32 {n.r}, ptr {q}"
 jmp B
 lbl B
 mv("h",op("load i32, ptr {q}"),c)
gchar(e,v,q)=
 n=op("lshr i64 {v.r}, 35")
 i=q.k=="num" and q.i<0?op("add i64 {n}, {q.i}"):i64 ex q
 pr=0
 if e.a[0].k=="var": pr=proven(e.a[0].s,0,q)
 if not pr: guard(op("icmp ult i64 {i}, {n}"),e,0)
 p=op("getelementptr i8, ptr @H, i64 {op("add i64 {op("and i64 {v.r}, 34359738367")}, {i}")}")
 vib(op("zext i8 {op("load i8, ptr {p}, align 1{tag "chr"}")} to i64"),8)
# --- quantifiers
bodyx(b)=
 if b.k=="block":
  blockl b.a[0].a
  return ex b.a[1]
 ex b
isel(k)=k=="sum" or k=="count" or k=="prod" or k=="min" or k=="max"
bodyl(b)=L [nd("expr","",[L [b]],b.ln)]
gred(e)=
 global BIND,INSUM
 k=e.s
 gs=e.a[1].a
 b=e.a[2]
 t=gty e
 if k=="sort": return sortq e
 bt=gty b
 isf=bt.k=="f"
 if isel k and (bt.k=="i" or isf) and not oSM and not NOKERN:
  w=walk b
  ok=1
  for n in w: if n.k=="set" or n.k=="aug" or n.k=="while" or n.k=="for": ok=0
  if ok:
   it=nest(gs,nocur(),16)
   if it.ok and len it.rows and len it.rows*len w<=400:
    names=[g in gs: g.s]
    for n in w: if (n.k=="red" or n.k=="comp") and not nested(n,names): ok=0
    if ok:
     sb=copy BIND
     si=INSUM
     INSUM=k=="sum"
     r=VOID()
     for j,ix in it.rows:
      for q,v in ix: BIND[names[q]]=ci v
      v=ex b
      if k=="count":
       z=b1 v
       v=v.c?V("i",str int ctrue v,I 1,1,ctrue v,0.,""):vib(op("zext i1 {z} to i64"),1)
      r=j==0?v:k=="min" or k=="max"?pick(k,r,v):ari(k=="prod"?"*":"+",r,v,nil,nil,e,r.k=="f" or v.k=="f"?FAST:"")
     BIND=sb
     INSUM=si
     return t.k!="f" or r.k=="f"?r:vf conv(r,FL())
 unbind b
 h=enter(e,bodyl b)
 ar=k.starts("arg")
 mm=k.find("max")>=0?"max":"min"
 E=lab()
 K=kt("any",b,e)
 K.r=h
 K.s=E
 if k=="any" or k=="all":
  p=slot "i1"
  em("store i1 {k=="any"?"false":"true"}, ptr {p}")
  K.p=p
  gnest(gs,K,b,h,1)
  jmp E
  lbl E
  leaveh h
  return vb op("load i1, ptr {p}")
 K.k="red"
 ct=isf?FL():bt.k!="S"?I 63:SS()
 T_=lt ct
 p=slot T_
 si=INSUM
 INSUM=k=="sum"
 if k=="sum" or k=="count":
  z=isf and k=="sum"?hexfl 0.:"0"
  if k=="count":
   T_="i64"
   p=slot T_
 elif k=="prod": z=isf?hexfl 1.:"1"
 elif bt.k=="S": z="0"
 elif isf: z=mm=="max"?"0xFFF0000000000000":"0x7FF0000000000000"
 else: z=mm=="max"?"-9223372036854775808":"9223372036854775807"
 sm=bt.b<=8?16:bt.b<=16?32:0                 # running minimum or maximum of narrow values: narrow registers, more of them at once
 K.w=mm
 if (k=="min" or k=="max") and bt.k=="i" and sm and not oSM:
  T_="i{sm}"
  z=k=="max"?"-1":str((1<<(sm-1))-1)
  p=slot T_
  em "store {T_} {z}, ptr {p}"
  K.k="small"
  K.p=p
  K.T=T_
  gnest(gs,K,b,h,1)
  leaveh h
  INSUM=si
  v_=op("load {T_}, ptr {p}")
  guard(op("icmp ne {T_} {v_}, {z}"),e,4)
  return val(op("sext {T_} {v_} to i64"),t)
 em "store {T_} {z}, ptr {p}"
 hs=""
 if ar or bt.k=="S" and (k=="min" or k=="max"):
  hs=slot "i1"
  em "store i1 false, ptr {hs}"
 gc=ct
 bp=""
 if ar:
  K.d=firstvar gs
  gc=vcell K.d
  bp=slot lt gc
  em("store {lt gc} {zero gc}, ptr {bp}")
 K.p=p
 K.T=T_
 K.ct=ct
 K.h=hs
 K.m=bp
 gnest(gs,K,b,h,1)
 leaveh h
 INSUM=si
 v_=op("load {T_}, ptr {p}")
 if hs!="": guard(op("load i1, ptr {hs}"),e,4)
 elif k=="min" or k=="max": guard(isf?op("fcmp une double {v_}, {z}"):op("icmp ne i64 {v_}, {z}"),e,4)
 if ar: return val(op("load {lt gc}, ptr {bp}"),gc)
 k=="count"?vib(v_,62):val(v_,ct)
firstvar(gs)=
 for g in gs: if g.k!="if": return g.k=="rng"?g.s:g.a[0].a[0].s
 ""
loopvar(n)=n in BIND?getvar n:val(op("load {lt vcell n}, ptr {varp n}"),vcell n)
runk(K,nx)=
 k=K.k
 b=K.b
 e=K.e
 if k=="for":
  LOOPS.push(Lp(nx,K.s,K.r,len REGS))
  blockl b.a
  _=pop LOOPS
 elif k=="any":
  any_=e.s=="any"
  c=b1 bodyx b
  A=lab()
  br(c,any_?A:nx,any_?nx:A)
  lbl A
  em("store i1 {any_?"true":"false"}, ptr {K.p}")
  jmp K.s
  dead()
 elif k=="small":
  y=op("trunc i64 {i64 bodyx b} to {K.T}")
  o=op("load {K.T}, ptr {K.p}")
  em("store {K.T} {call(K.T,"llvm.s{e.s}.{K.T}",["{K.T} {o}","{K.T} {y}"])}, ptr {K.p}")
 elif k=="red":
  kd=e.s
  v=bodyx b
  if kd=="count":
   v=vb b1 v
   o=op("load i64, ptr {K.p}")
   em("store i64 {op("add i64 {o}, {i64 v}")}, ptr {K.p}")
   return
  ov=val(op("load {K.T}, ptr {K.p}"),K.ct)
  if kd=="sum" or kd=="prod":
   em("store {K.T} {conv(ari(kd=="sum"?"+":"*",ov,v,nil,nil,e,K.ct.k=="f"?FAST:""),K.ct)}, ptr {K.p}")
   return
  if K.h!="":
   h=op("load i1, ptr {K.h}")
   z=b1 gcmp(K.w=="max"?">":"<",v,ov)
   c=op("or i1 {z}, {op("xor i1 {h}, true")}")
   A=lab()
   br(c,A,nx)
   lbl A
   em "store i1 true, ptr {K.h}"
   em("store {K.T} {conv(v,K.ct)}, ptr {K.p}")
   if K.m!="":
    gc=vcell K.d
    w=loopvar K.d
    if K.r!=nil: w=survive(w,gc,K.r.r.mk)
    em("store {lt gc} {conv(w,gc)}, ptr {K.m}")
   return
  em("store {K.T} {conv(pick(K.w,ov,v),K.ct)}, ptr {K.p}")
 elif k=="matc":
  p=gat(K.d,op("add i64 {op("mul i64 {K.ix[0]}, {K.w}")}, {K.ix[1]}"),K.ec)
  storep(p,into(K.h,bodyx b,K.ec,K.t),K.ec)
 elif k=="each":
  i=op("load i64, ptr {K.p}")
  p=gat(K.d,i,K.ec)
  storep(p,into(K.h,bodyx b,K.ec,K.t),K.ec)
  em("store i64 {op("add nuw nsw i64 {i}, 1")}, ptr {K.p}")
 elif k=="rng":
  p=gat(K.d,K.ix[0],K.ec)
  storep(p,into(K.h,bodyx b,K.ec,K.t),K.ec)
 elif k=="push": gpush(K.h,bodyx b,K.t)
 elif k=="plain":
  o=K.ix[0]
  if len K.ix>1: o=op("add i64 {op("mul i64 {o}, {K.w}")}, {K.ix[1]}")
  p=K.p!=""?op("getelementptr {stt K.ec}, ptr {K.p}, i64 {o}"):gat(K.d,o,K.ec)
  storep(p,bodyx b,K.ec)
 elif k=="dir":
  o=K.ix[0]
  if len K.ix>1: o=op("add nsw i64 {op("mul nsw i64 {o}, {K.z[1]}")}, {K.ix[1]}")
  p=dirat(K.d,o,K.p)
  storep(p,bodyx b,K.ec)
 elif k=="sort":
  x=loopvar K.d
  v=bodyx b
  gpush(K.h,x,K.t)
  wl=lof I 63
  kc=K.ct
  for j,h in K.ix:
   q=kc.k!="T"?v:val(op("extractvalue {lt kc} {v.r}, {j}"),kc.a[j])
   gpush(h,vi order(q,kc.k=="T"?kc.a[j]:kc),wl)
 elif k=="join":
  if K.s!="":
   A=lab()
   B=lab()
   E=lab()
   br(op("load i1, ptr {K.s}"),A,B)
   lbl A
   em "store i1 false, ptr {K.s}"
   jmp E
   lbl B
   cv("rt_puts",["i64 {K.p}"])
   jmp E
   lbl E
  jout b
gredarr(e)=
 n="e.{e.id}"
 x=e.a[1]
 c=gty x
 ec=c.k=="S"?I 8:F c.a[0]
 v=var(n,e.ln)
 ns=[S n]
 if e.s.starts("arg"):
  i="i.{e.id}"
  GI.vars[i]=I 32
  ns=[S i,S n]
 GI.vars[n]=ec
 q=nd("red",e.s,[nil,L [nd("each","",[L ns,x],e.ln)],v],e.ln)
 GI.ty[v.id]=F ec
 GI.ty[q.id]=e.s.starts("arg")?I 32:gty e
 gred q
# a table of which only the last element is read afterwards need not be stored: rolling row or wavefront
lastonly(e)=
 global LASTUSE
 v=e.rec
 t=gty e
 w=walk L GI.f.body
 rf=[n in w,n.k=="var" and n.s==v: n]
 ow={0:1}
 for n in walk e: if n.k=="var" and n.s==v: ow[n.id]=1
 if t.k!="X" or v in SHARED or rf[0].id in ow: return 0
 lu=e
 ls={0:1}
 for n in w: if n.k=="idx" and n.a[0].k=="var" and n.a[0].s==v and len n.a[1].a==2:
  h=1
  for x in n.a[1].a: if x.k!="num" or x.i!=-1: h=0
  if h:
   if len ls==1: lu=n
   ls[n.a[0].id]=1
 for n in rf[1:]: if not n.id in ow and not n.id in ls: return 0
 LASTUSE=lu
 if not kern(e,"","",v): return 0
 r=KV
 c=F t.a[0]
 p=slot stt c
 storep(p,r,c)
 LASTV[GI.name+"|"+v]=p
 LASTC[GI.name+"|"+v]=c
 1
rectable(e)=
 h=gcomp e
 n=hlen h.r
 guard(op("icmp ne i64 {op("mul i64 {n}, {hwid h.r}")}, 0"),LASTUSE,0)
 l=op("sub i64 {hlen h.r}, 1")
 w=hwid h.r
 c=F(gty(e).a[0])
 d=hdr(h.r,0)
 m=hlen h.r
 loadp(gat(d,op("sub i64 {op("mul i64 {m}, {w}")}, 1"),c),c)
# the table is visible under its name before it is filled; elements not filled yet read as zero
bindrec(e,h)=
 if e.rec!="":
  cv("rt_clear0",["i32 {h}","i64 {stz F(gty(e).a[0])}"])
  setvar(e.rec,mv("h",h,gty e))
IMPURE=set "pop read put run env has drop warn exepath"
INP2=set "line lines words ints input time"
# can be evaluated twice: no user function, no reading, nothing taken away
pure(e)=
 for n in walk e:
  if n.k=="block" or n.k=="set" or n.k=="aug": return 0
  if n.k=="call" and (n.id in GI.calls or n.s in IMPURE): return 0
  if n.k=="var" and n.s in INP2 and not gvar(GI,n.s): return 0
 1
gcomp(e)=
 gs=e.a[0].a
 b=e.a[1]
 t=gty e
 ec=F t.a[0]
 z=stz ec
 if t.k=="X" or len gs==1:
  im=0
  for g in gs: if g.k=="rng" and not (pure g.a[1] and pure g.a[2]): im=1
  if im:                                     # bounds with side effects: evaluated once, used for size and loop
   q=nolist()
   for g in gs:
    ab=nolist()
    for x in g.a[1:3]:
     if pure x: ab.push(x)
     else:
      y=var("bnd.{x.id}",g.ln)
      GI.vars[y.s]=gty x
      GI.ty[y.id]=gty x
      BIND[y.s]=ex x
      ab.push(y)
    q.push(rng(g.s,ab[0],ab[1],g.a[3],g.i,g.ln))
   e2=nd("comp","",[L q,b],e.ln)
   e2.rec=e.rec
   GI.ty[e2.id]=t
   return gcomp e2
 unbind b
 K=kt("matc",b,e)
 K.t=t
 K.ec=ec
 K.on=1
 g=gs[0]
 if t.k=="X":
  ns=nos()
  for q in gs:
   l=i64 ex q.a[1]
   ns.push(op("sub i64 {bound(q.a[2],q.i)}, {l}"))
  h=call("i32","rt_matrix",["i64 {ns[0]}","i64 {ns[1]}","i64 {z}"])
  K.w=hwid h
  K.d=hdr(h,0)
 elif len gs==1 and (g.k=="rng" and g.a[3]==nil or g.k=="each" and (gty(g.a[1]).k=="L" or gty(g.a[1]).k=="S") and not (g.a[1].k=="var" and not gvar(GI,g.a[1].s))):   # length known in advance
  K.k=g.k
  if g.k=="rng":
   l=i64 ex g.a[1]
   H=bound(g.a[2],g.i)
   n=call("i64","llvm.smax.i64",["i64 {op("sub i64 {H}, {l}")}","i64 0"])
  elif isdir g.a[1]: n=str dcount DIR[vk(GI,g.a[1].s)]
  else:
   v=ex g.a[1]
   if g.a[1].k!="var":                       # evaluated once: the loop runs over the value just computed
    t0=gty g.a[1]
    x0=var("src.{e.id}",g.ln)
    GI.vars[x0.s]=t0
    GI.ty[x0.id]=t0
    BIND[x0.s]=v
    gs=[nd("each","",[g.a[0],x0],g.ln)]
    if v.k=="h" and stable(t0,""): VO[v.r]=look(v.r,t0)
   n=v.k=="h"?hlen v.r:op("lshr i64 {v.r}, 35")
  h=call("i32","rt_list",["i64 {n}","i64 {z}"])
 else:
  K.k="push"
  h=call("i32","rt_list",["i64 0","i64 {z}"])
 K.h=h
 bindrec(e,h)
 if K.k!="push" and e.rec=="" and kern(e,h,"",""): return mv("h",h,t)
 if K.k=="each":                             # index comes from a counter
  K.on=0
  K.p=slot "i64"
  em "store i64 0, ptr {K.p}"
 if K.k=="push": K.on=0
 elif K.k!="matc": K.d=hdr(h,0)
 r=enter(e,bodyl b)
 gnest(gs,K,b,r,1)
 leaveh r
 mv("h",h,t)
dirfill(v,x)=
 k=vk(GI,v)
 d=DIR[k]
 n=dcount d
 t=stt d.ec
 z=stz d.ec
 p=dirptr k
 g="@d."+v
 slf=usesvar(x,v)
 if not d.small and n*z>=1<<21: cv("rt_hugeat",["ptr {p}","i64 {n*z}"])
 if d.two: p=op("load ptr, ptr {g}.q{tag "global"}")
 elif slf and d.small: p=slot "[{n} x {t}]"
 if x.k=="lit" or x.k=="mlit":
  vs_=[V("","",nil,0,0,0.,"")][:0]
  for y in x.a[0].a:
   if x.k=="lit": vs_.push(ex y)
   else: for q in y.a[0].a: vs_.push(ex q)
  for j,q in vs_: storep(dirat(k,str j,p),q,d.ec)
 elif x.k=="comp":
  unbind x.a[1]
  dimset d.z
  if not kern(x,"",p,""):
   r=enter(x,bodyl x.a[1])
   K=kt("dir",x.a[1],x)
   K.d=k
   K.p=p
   K.z=d.z
   K.ec=d.ec
   K.on=1
   gnest(x.a[0].a,K,x.a[1],r,1)
   leaveh r
 else:
  q=x.k=="bin"?ex x.a[1].a[0].a[0]:ci 0
  f=frb("0",str n,"1",0)
  storep(dirat(k,f.i,p),q,d.ec)
  fre f
 if d.two:
  o=op("load ptr, ptr {g}.p{tag "global"}")
  em("store ptr {p}, ptr {g}.p{tag "global"}")
  em("store ptr {o}, ptr {g}.q{tag "global"}")
 elif slf and d.small:
  f=frb("0",str n,"1",0)
  a=dirat(k,f.i,"")
  storep(a,loadp(dirat(k,f.i,p),d.ec),d.ec)
  fre f
dimset(z)=
 global DIRDIMS
 DIRDIMS=z
greaches(i,goal)=
 seen={}
 todo=[k in i.cl: i.calls[k]]
 while len todo:
  x=pop todo
  if x==goal: return 1
  if not x.name in seen:
   seen[x.name]=1
   for k in x.cl: todo.push(x.calls[k])
 0
# try the lane engine; true when it did the job.  For arrays: when an index check fails at run time the ordinary code runs instead
kern(e,h,ptr,rec)=
 global FALLB,NOTILE
 r=kernel(e,h,ptr,rec)
 if r==3:                                    # small sizes: the same without blocking
  E=FALLB
  nt=NOTILE
  NOTILE=1
  r=kernel(e,h,ptr,rec)
  NOTILE=nt
  if r==1:
   jmp E
   lbl E
   return 1
  if r==2:
   E2=FALLB
   plain(e,h,ptr,E2)
   jmp E
   lbl E
   return 1
  FALLB=E
  r=2
 if r==2:
  plain(e,h,ptr,FALLB)
  return 1
 r
# the array expression without the lane engine
plain(e,h,ptr,E)=
 global NOKERN
 NOKERN+=1
 K=kt("plain",e.a[1],e)
 K.ec=F(gty(e).a[0])
 K.on=1
 K.p=ptr
 if ptr=="":
  K.d=hdr(h,0)
  K.w=hwid h
 elif len DIRDIMS>1: K.w=str DIRDIMS[1]
 gnest(e.a[0].a,K,e.a[1],nil,1)
 jmp E
 lbl E
 NOKERN-=1
# 64 bit word that sorts like v; strings are compared at the end
order(v,c)=
 c=F c
 if c.k=="S": return v.r
 if c.k=="f":
  b=op("bitcast double {conv(v,c)} to i64")
  m=op("ashr i64 {b}, 63")
  return op("xor i64 {b}, {op("or i64 {m}, -9223372036854775808")}")
 op("xor i64 {conv(v,I 63)}, -9223372036854775808")
# sort gens: key   ->  list of the first generator's elements ordered by key; tuples compare component by component
sortq(e)=
 gs=e.a[1].a
 b=e.a[2]
 t=gty e
 kc=gty b
 unbind b
 ks=kc.k=="T"?[x in kc.a: F x]:[kc]
 K=kt("sort",b,e)
 K.d=firstvar gs
 K.t=t
 K.ct=kc
 K.h=call("i32","rt_list",["i64 0","i64 {stz F(t.a[0])}"])
 for _ in ks: K.ix.push(call("i32","rt_list",["i64 0","i64 8"]))
 gnest(gs,K,b,nil,1)
 n=hlen K.h
 permuted(K.h,[h in K.ix: addr(hdr(h,0),0)],[c in ks: int(c.k=="S")],n,t)
permuted(h,ks,kd,n,t)=
 ec=F t.a[0]
 z=stz ec
 pm=call("i32","rt_list",["i64 {n}","i64 4"])
 pc=I 32
 f=frb("0",n,"1",0)
 storep(gat(hdr(pm,0),f.i,pc),mv("i",f.i,pc),pc)
 fre f
 if len ks==1: cv("rt_sortby",["i64 "+op("ptrtoint ptr {ks[0]} to i64"),"i32 {pm}","i64 {n}","i64 {kd[0]}"])
 else:
  q=slot "[{len ks} x i64]"
  m=0
  for j,p in ks:
   x=op("ptrtoint ptr {p} to i64")
   em("store i64 {x}, ptr {op("getelementptr i64, ptr {q}, i64 {j}")}")
   m+=kd[j]<<j
  cv("rt_sortkeys",["i64 "+op("ptrtoint ptr {q} to i64"),"i32 {pm}","i64 {n}","i64 {len ks}","i64 {m}"])
 o=call("i32","rt_list",["i64 {n}","i64 {z}"])
 f=frb("0",n,"1",0)
 a=gat(hdr(o,0),f.i,ec)
 d=hdr(h,0)
 storep(a,loadp(gat(d,loadp(gat(hdr(pm,0),f.i,pc),pc).r,ec),ec),ec)
 fre f
 mv("h",o,t)
OWNK=set "comp lit slice typed bin"
sortlist(v,e,x)=
 t=F v.t
 ec=F t.a[0]
 z=stz ec
 if (ec.k=="i" or ec.k=="f" or ec.k=="S") and not (ec.k=="f" and z==4):
  ow=x.k in OWNK or x.k=="var" and not gvar(GI,x.s) or x.k=="call" and not x.id in GI.calls and not x.s in FIELDS and x.s!="pop" and x.s!="get"       # a temporary is sorted in place
  h=ow?v.r:call("i32","rt_sub",["i32 {v.r}","i64 0","i64 4611686018427387904","i64 {z}","i64 0"])
  cv("rt_sort",["i32 {h}","i64 {ec.k=="S"?1:ec.k=="f"?2:ec.fix=="i32"?3:0}","i64 {z}"])
  return mv("h",h,t)
 if ec.k!="T": bad(e,"cannot sort a {show t}; use  sort x in a: key")
 n=hlen v.r
 w=I 63
 ks=nos()
 for j,c in ec.a:
  k=call("i32","rt_list",["i64 {n}","i64 8"])
  f=frb("0",n,"1",0)
  a=gat(hdr(k,0),f.i,w)
  q=loadp(gat(hdr(v.r,0),f.i,ec),ec).r
  storep(a,vi order(val(op("extractvalue {lt ec} {q}, {j}"),c),c),w)
  fre f
  ks.push(addr(hdr(k,0),0))
 permuted(v.r,ks,[c in ec.a: int(F(c).k=="S")],n,t)
# --- calls
# [..].join(sep) written straight into the new string, when producing the pieces neither allocates nor prints
calm(q)=
 if allocs(GI,q): return 0
 for n in walk q:
  if n.k=="call" and n.id in GI.calls: if not GI.calls[n.id].quiet: return 0
  if n.k=="var" and n.s in INPUTS and not gvar(GI,n.s) or n.k=="block" or n.k=="red": return 0
 1
plainv(q)=
 k=gty(q).k
 k=="i" or k=="f" or k=="S"
isbuilt(q)=q.k=="call" and not q.id in GI.calls and (q.s=="chr" or q.s=="str")
jcan(q)=
 if q.k=="str": return 1
 if q.k=="fmt":
  for p in q.a[0].a: if p.k!="$" and not (calm p.a[0] and plainv p.a[0]): return 0
  return 1
 if q.k=="cond": return calm q.a[0] and jcan q.a[1] and jcan q.a[2]
 if isbuilt q: return calm q.a[1].a[0] and plainv q.a[1].a[0]
 gty(q).k=="S" and calm q
jout(q)=
 if q.k=="str": cv("rt_puts",["i64 {lit q.s}"])
 elif q.k=="fmt":
  for p in q.a[0].a:
   if p.k=="$": cv("rt_puts",["i64 {lit p.s}"])
   else: gfmt(ex p.a[0],p.a[1].s)
 elif q.k=="cond":
  A=lab()
  B=lab()
  E=lab()
  br(b1 ex q.a[0],A,B)
  lbl A
  jout q.a[1]
  jmp E
  lbl B
  jout q.a[2]
  jmp E
  lbl E
 elif isbuilt q:
  v=ex q.a[1].a[0]
  if q.s=="chr": cv("rt_char",["i32 "+op("trunc i64 {i64 v} to i32")])
  else: gfmt(v,"")
 else: cv("rt_puts",["i64 {ex(q).r}"])
joined(x,sp)=
 gs=x.a[0].a
 b=x.a[1]
 if x.rec!="": return nil
 for g in gs: if not calm g: return nil
 if not jcan b: return nil
 t=ex sp
 K=kt("join",b,x)
 K.p=t.r
 if not (t.c==3 and t.cs==""):
  K.s=slot "i1"
  em "store i1 true, ptr {K.s}"
 unbind b
 cv("rt_sbegin",nos())
 gnest(gs,K,b,nil,1)
 vs call("i64","rt_send",nos())
# call of a mathematical function; the first few places get the code itself, which saves the call and lets the loop around it overlap
maths(f,v)=
 global NMATH
 r=call("double","rt_{f}",[x in v: "double {x}"])
 if (f=="exp" or f=="log" or f=="sin" or f=="cos") and not oSM and NMATH<8 and (GI.hot or GI.loops):
  NMATH+=1
  OUT[-1]+=" alwaysinline"
 vf r
gcall(e)=
 f=e.s
 as_=e.a[1].a
 t=gty e
 uc=e.id in GI.calls
 if len as_ and not uc: if isdir as_[0]:
  if f=="len": return ci DIR[vk(GI,as_[0].s)].z[0]
  if f=="swap":
   _,p,c=gelem nd("idx","",[as_[0],L [as_[1]]],e.ln)
   _,q,c=gelem nd("idx","",[as_[0],L [as_[2]]],e.ln)
   x=loadp(p,c)
   y=loadp(q,c)
   storep(p,y,c)
   storep(q,x,c)
   return VOID()
 if uc:
  i=GI.calls[e.id]
  xs=[j,x in as_: conv(ex x,i.ps[j])]
  rk=F(i.ret).k
  rt=rk=="V" or rk==""?"void":lt i.ret
  s="call {oCC} {rt} @f.{i.name}("+[j,x in xs: "{lt i.ps[j]} {x}"].join(", ")+")"
  if rt=="void":
   em s
   return VOID()
  return val(op s,i.ret)
 if f in VALS:
  c=F t
  r="zeroinitializer"
  for j,x in as_:
   v=ex x
   r=op("insertvalue {lt c} {r}, {lt c.a[j]} {conv(v,c.a[j])}, {j}")
  return mv("T",r,c)
 if f in FIELDS:
  d=layout f
  vs_=[x in as_: ex x]
  a=call("i64","rt_new",["i64 {LAYZ[f]}"])
  h=op("trunc i64 {op("lshr exact i64 {a}, 3")} to i32")
  for j,n in FORD[f]:
   c=F FIELDS[f][n]
   if j<len vs_: v=vs_[j]
   elif c.k=="i" or c.k=="": v=V("i",zero c,c,1,0,0.,"")
   else: v=val(zero c,c)
   r=narrow(conv(owned(v,c),c),c)
   em("store {stt c} {r}, ptr {addr(h,d[n])}, align {c.k=="T"?4:stz c}{tag "{f}.{n}"}")
  return mv("h",h,t)
 if f=="push":
  v=ex as_[1]
  h_=grown as_[0]
  gpush(h_.r,v,F h_.t)
  return VOID()
 if f=="insert":
  h_=grown as_[0]
  c=F h_.t
  ec=F c.a[0]
  i_=i64 ex as_[1]
  v=into(h_.r,ex as_[2],ec,c)
  cv("rt_insert",["i32 {h_.r}","i64 {i_}","i64 {stz ec}","i64 {e.ln}"])
  storep(gat(hdr(h_.r,0),i_,ec),v,ec)
  return VOID()
 if f=="join" and as_[0].k=="comp":
  r_=joined(as_[0],as_[1])
  if r_!=nil: return r_
 if f=="put":
  x=as_[0]
  if x.k=="call" and x.s=="chr" and not x.id in GI.calls: cv("rt_char",["i32 "+op("trunc i64 {i64 ex x.a[1].a[0]} to i32")])
  else: gwrite(x.k=="fmt"?x.a[0].a:x.k=="str"?[S x.s]:[L [x,S ""]])
  return VOID()
 call2(e,f,as_,[x in as_: ex x],t)
call2(e,f,as_,v,t)=
 n=len v
 a=VOID()
 if n: a=v[0]
 ln="i64 {e.ln}"
 if f=="len": return vib(a.k=="S"?op("lshr i64 {a.r}, 35"):F(a.t).k=="M"?mlen a.r:op("mul i64 {hlen a.r}, 1"),32)
 if f=="int":
  if a.k=="S": return vi call("i64","rt_int",["i64 {a.r}",ln,"i1 {n>1?"true":"false"}","i64 {n>1?i64 v[1]:"0"}"])
  return a.k=="f"?vi sat a.r:a
 if f=="float": return vf(a.k=="S"?call("double","rt_float",["i64 {a.r}",ln]):conv(a,FL()))
 if f=="str":
  if a.k=="S": return a
  cv("rt_sbegin",nos())
  gfmt(a,"")
  return vs call("i64","rt_send",nos())
 if f=="chr": return vs call("i64","rt_chr",["i64 {i64 a}"])
 if f=="floor" or f=="ceil": return a.k=="f"?vi fpi(f,a.r):a
 if f=="abs":
  if a.k=="f": return vf call("double","llvm.fabs.f64",["double {a.r}"])
  DECL["abs"]="declare i64 @llvm.abs.i64(i64, i1)"
  return vi op("call i64 @llvm.abs.i64(i64 {i64 a}, i1 false)")
 if f=="ones": return vib(call("i64","llvm.ctpop.i64",["i64 {i64 a}"]),8)
 if f=="sqrt": return vf call("double","llvm.sqrt.f64",["double {conv(a,FL())}"])
 if f in MATH: return maths(f,[x in v: conv(x,FL())])
 c=new()
 if a.t!=nil: c=F a.t
 ec=c
 if len c.a: ec=F c.a[0]
 if f=="pop":
  m=hlen a.r
  guard(op("icmp ne i64 {m}, 0"),e,4)
  if n>1:
   i=i64 v[1]
   guard(op("icmp ult i64 {i}, {m}"),e,0)
   r=loadp(gat(hdr(a.r,0),i,ec),ec)
   cv("rt_remove",["i32 {a.r}","i64 {i}","i64 {stz ec}"])
   return r
  q=op("add nsw i64 {m}, -1")
  r=loadp(gat(hdr(a.r,0),q,ec),ec)
  x=op("trunc i64 {q} to i32")
  em("store i32 {x}, ptr {addr(a.r,4)}, align 4{tag "hdr"}")
  return r
 if f=="swap":
  m=hlen a.r
  i=i64 v[1]
  j=i64 v[2]
  guard(op("icmp ult i64 {i}, {m}"),e,0)
  guard(op("icmp ult i64 {j}, {m}"),e,0)
  d=hdr(a.r,0)
  p=gat(d,i,ec)
  q=gat(d,j,ec)
  x_=loadp(p,ec)
  y_=loadp(q,ec)
  storep(p,y_,ec)
  storep(q,x_,ec)
  return VOID()
 if f=="clear":
  if c.k=="M": cv("rt_mclear",["i32 {a.r}"])
  else: em("store i32 0, ptr {addr(a.r,4)}, align 4{tag "hdr"}")
  return VOID()
 if f=="resize":
  cv("rt_resize",["i32 {a.r}","i64 {i64 v[1]}","i64 {stz ec}"])
  return VOID()
 if f=="del":
  k,kd,es=gkey(c,[as_[1]])
  cv("rt_mdel",["i32 {a.r}","i64 {k}","i64 {kd}","i64 {es}"])
  return VOID()
 if f=="get":
  k,kd,es=gkey(c,[as_[1]])
  vt=c.a[1]
  q=slot lt vt
  em("store {lt vt} {conv(v[2],vt)}, ptr {q}")
  A=lab()
  B=lab()
  br(call("i1","rt_mhas",["i32 {a.r}","i64 {k}","i64 {kd}","i64 {es}"]),A,B)
  lbl A
  p=op("getelementptr i8, ptr @H, i64 {call("i64","rt_mget",["i32 {a.r}","i64 {k}","i64 {kd}","i64 {es}"])}")
  em("store {lt vt} {loadv(p,vt,0).r}, ptr {q}")
  jmp B
  lbl B
  return val(op("load {lt vt}, ptr {q}"),vt)
 if f=="split": return mv("h",call("i32","rt_split",["i64 {a.r}","i64 {n>1?v[1].r:"0"}"]),t)
 if f=="join": return vs call("i64","rt_join",["i32 {a.r}","i64 {v[1].r}"])
 if f=="find": return vi call("i64","rt_find",["i64 {a.r}","i64 {v[1].r}","i64 {n>2?i64 v[2]:"0"}"])
 if f=="replace": return vs call("i64","rt_replace",[x in v: "i64 {x.r}"])
 if f=="upper" or f=="lower": return vs call("i64","rt_case",["i64 {a.r}","i32 {int(f=="upper")}"])
 if f=="trim": return vs call("i64","rt_trim",["i64 {a.r}"])
 if f=="starts" or f=="ends": return vb call("i1","rt_{f}",["i64 {a.r}","i64 {v[1].r}"])
 if f=="sort": return sortlist(a,e,as_[0])
 if f=="rev":
  if a.k=="S": return vs call("i64","rt_srev",["i64 {a.r}"])
  tc=F t.a[0]
  m=hlen a.r
  h=call("i32","rt_list",["i64 {m}","i64 {stz tc}"])
  g=frb("0",m,"1",0)
  q=gat(hdr(h,0),g.i,tc)
  d=hdr(a.r,0)
  storep(q,loadp(gat(d,op("sub i64 {op("sub i64 {m}, 1")}, {g.i}"),tc),tc),tc)
  fre g
  return mv("h",h,t)
 if f=="copy":
  if c.k=="M": return mv("h",call("i32","rt_mcopy",["i32 {a.r}","i64 {kwords c.a[0]+words c.a[1]}"]),t)
  return mv("h",call("i32","rt_sub",["i32 {a.r}","i64 0","i64 4611686018427387904","i64 {stz ec}","i64 0"]),t)
 if f=="keys" or f=="vals":
  tc=F t.a[0]
  m=mlen a.r
  h=call("i32","rt_list",["i64 {m}","i64 {stz tc}"])
  s=esb(a.r,c)
  q=gat(hdr(h,0),s.n,tc)
  storep(q,f=="keys"?loadv(s.q,c.a[0],koff c.a[0]):loadv(s.q,c.a[1],kwords c.a[0]),tc)
  ese s
  return mv("h",h,t)
 if f=="read": return vs call("i64","rt_read",["i64 {a.r}",ln])
 if f=="write":
  cv("rt_write",["i64 {a.r}","i64 {v[1].r}",ln])
  return VOID()
 if f=="exit":
  cv("rt_exit",["i64 {i64 a}"])
  return VOID()
 if f=="flush":
  cv("rt_flush",nos())
  return VOID()
 if f=="run": return vi call("i64","rt_run",["i32 {a.r}"])
 if f=="env": return vs call("i64","rt_env",["i64 {a.r}"])
 if f=="exepath": return vs call("i64","rt_exepath",nos())
 if f=="warn":
  cv("rt_warn",["i64 {a.r}"])
  return VOID()
 if f=="has" or f=="drop": return vi call("i64","rt_{f}",["i64 {a.r}"])
 if f=="bytes": return vs call("i64","rt_bytes",["i32 {a.r}","i64 {stz ec}"])
 if f=="bits": return vi op("bitcast double {conv(a,FL())} to i64")
 if f!="mulhi": bad(e,"unknown function {f}")
 x=op("zext i64 {i64 a} to i128")
 y=op("mul i128 {x}, {op("zext i64 {i64 v[1]} to i128")}")
 vi op("trunc i128 {op("lshr i128 {y}, 64")} to i64")
