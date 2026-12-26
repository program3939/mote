# Lane engine: explicit SIMD code for numeric kernels.  Value ranges and LLVM IR are produced in one pass; the pass is repeated until no
# range changes any more, the text of the last round is the kernel.
# Its tree uses the nodes of ast.mo:  num var bin un cond nary block red idx [x L] dim fn s [_ x] rng each if set [L names, L] while expr
#  bound i 1 = floor, 0 = ceil [x]   comp [L gens, x]
use expr
# value: k i int, b bool, f float, 0 nothing; r reference, w bits, v is it a vector, lo hi range, cc constant (1 ci, 2 cf), st base: base+st*lane, ln la lb: loop variable plus la..lb
struct Q k r w v lo hi cc ci cf st base ln la lb
struct Rn a b
struct Vt f lo hi
struct Ga name dims dir n ty w u f lo hi
struct Dz o a t cu vs blk bi
struct Fi ok p H S bd en i nn
# what to do inside a loop nest
struct Kc k x key gs body sk nx g cds olo ohi ov W ia ib pre wh post ref cm dv md ln L R n oi idn ar mx ac
IMIN=1<<63
IMAX=~IMIN
xW=0
xLW=32
xMW=8
xVS={"":1}
xMK=""
xWM=0
xPD=0
xCU={"":Rn(0,0)}
xBI={"":Q("0","",0,0,0,0,0,0,0.,0,nil,"",0,0)}
xVT={"":Vt(0,0,0)}
xLN={"":Rn(0,0)}
xCH=0
xRD=0
xTH=[0]
xWV=""
xWF=0
xGL=nos()
xGN={"":1}
xDC={"":""}
xMD=nos()
xGR=-1
xLA=0
xNF={"":1}
xIN=0
xCS=[xBI[""]]
xWR=""
xWL=0
xWH=0
xWN=0
xRC=0
xBAD=0
xRG=[LB]
xTY=""
xRW=0
xUP=""
xLF=""
xDG=""
xP1=""
xP2=""
xRR=xBI[""]
xTI={"":1}
xMT=0
GA={"":Ga("",[0],"","","",0,0,0,0,0)}
q0(k,r,w,v,lo,hi)=Q(k,r,w,v,lo,hi,0,0,0.,0,nil,"",0,0)
qz()=q0("0","",0,0,0,0)
kno()=
 global xBAD
 xBAD=1
 qz()
wd(lo,hi)=
 for w in [8,16,32]: if lo>=-(1<<(w-1)) and hi<1<<(w-1): return w
 64
ki(x)=
 q=q0("i",str x,wd(x,x),0,x,x)
 q.cc=1
 q.ci=x
 q
kf(x)=
 q=q0("f",hexfl x,64,0,0,0)
 q.cc=2
 q.cf=x
 q
kb(b)=
 q=q0("b",b?"true":"false",1,0,b,b)
 q.cc=1
 q.ci=b
 q
cint(v)=v.cc==2?int v.cf:v.ci
cfl(v)=v.cc==2?v.cf:float v.ci
cbo(v)=v.cc==2?v.cf!=0.:v.ci!=0
ceq(v,n)=v.cc and cfl v==float n
isi(v)=v.k=="i" or v.k=="b"
# arithmetic on range ends
xOV=0
oadd(x,y)=
 global xOV
 r=x+y
 if ((x^r)&(y^r))<0: xOV=1
 r
osub(x,y)=
 global xOV
 r=x-y
 if ((x^y)&(x^r))<0: xOV=1
 r
omul(x,y)=
 global xOV
 if x==0 or y==0: return 0
 if x==-1: return osub(0,y)
 if y==-1: return osub(0,x)
 r=x*y
 if r%y!=0 or r//y!=x: xOV=1
 r
oshl(x,n)=
 global xOV
 r=x<<n
 if r>>n!=x: xOV=1
 r
sadd(x,y)=
 r=x+y
 ((x^r)&(y^r))<0?x<0?IMIN:IMAX:r
smul(x,y)=
 global xOV
 o=xOV
 xOV=0
 r=omul(x,y)
 if xOV: r=(x<0)!=(y<0)?IMIN:IMAX
 xOV=o
 r
sabs(x)=x==IMIN?IMAX:abs x
# --- emission
xs(n,ty)=
 if not n in ALLT:
  ALLT[n]=ty
  ALLN.push(n)
 n
vty(t,v)=v?"<{xW} x {t}>":t
rep(s)="<"+([s]*xW).join(", ")+">"
kcal(ret,name,as_)=
 if not name in xDC: xDC[name]="declare {ret} @{name}("+[a in as_: aty a].join(", ")+")"
 "call {ret} @{name}("+as_.join(", ")+")"
kca(ret,name,as_)=op(kcal(ret,name,as_))
kcv(name,as_)=em(kcal("void",name,as_))
acc()=xGR>=0?", !llvm.access.group !{xGR}":""
# try something without leaving code behind
dsv()=Dz(len OUT,len ALLN,TN,copy xCU,copy xVS,BLK,copy xBI)
drs(z)=
 global TN,xCU,xVS,BLK,xBI
 resize(OUT,z.o)
 for n in ALLN[z.a:]: del(ALLT,n)
 resize(ALLN,z.a)
 TN=z.t
 xCU=z.cu
 xVS=z.vs
 BLK=z.blk
 xBI=z.bi
# --- ranges
rnl(n)=n in xVT and not xVT[n].f?n in xCU?xCU[n].a:xVT[n].lo:0
rnh(n)=n in xVT and not xVT[n].f?n in xCU?xCU[n].b:xVT[n].hi:0
wlo(x)=
 if xRD<3: return x
 r=IMIN
 for t in xTH: if t<=x: r=max(r,t)
 r
whi(x)=
 if xRD<3: return x
 r=IMAX
 for t in xTH: if t>=x: r=min(r,t)
 r
kjoin(n,v)=
 global xCH
 if v.k=="0": return
 f=v.k=="f"
 if not n in xVT:
  xVT[n]=f?Vt(1,0,0):Vt(0,v.lo,v.hi)
  xCH=1
  return
 o=xVT[n]
 if f or o.f:
  if o.f: return
  xVT[n]=Vt(1,0,0)
 elif v.lo<o.lo or v.hi>o.hi:
  a=wlo min(v.lo,o.lo)
  b=whi max(v.hi,o.hi)
  if a==o.lo and b==o.hi: return
  xVT[n]=Vt(0,a,b)
 else: return
 xCH=1
knote(k,a,b)=
 global xCH
 if k in xLN: if xLN[k].a==a and xLN[k].b==b: return
 xLN[k]=Rn(a,b)
 xCH=1
lget(k,a,b)=k in xLN?xLN[k]:Rn(a,b)
# --- coercion
iota(w,st)="<"+[i<xW: "i{w} {st*i}"].join(", ")+">"
splat(ty,r)=
 a=op("insertelement <{xW} x {ty}> poison, {ty} {r}, i64 0")
 op("shufflevector <{xW} x {ty}> {a}, <{xW} x {ty}> poison, <{xW} x i32> zeroinitializer")
seen(w)=
 global xMW
 if xW: xMW=max(xMW,w)
# reference to integer value v at width w, as a vector if vc
kast(v,w,vc)=
 if v.k=="0": return vc?"zeroinitializer":"0"
 if v.k=="f":
  r=kfv(v,vc)
  return op("fptosi {vty("double",vc)} {r} to {vty("i{w}",vc)}")
 if v.cc: return vc?rep("i{w} {cint v}"):str cint v
 if v.st:
  b=kast(v.base,w,v.base.v)
  return op("add <{xW} x i{w}> {splat("i{w}",b)}, {iota(w,v.st)}")
 r=v.r
 if v.k=="b": r=op("zext {vty("i1",v.v)} {r} to {vty("i{w}",v.v)}")
 elif v.w!=w:
  o=v.w>w?"trunc":v.lo>=0?"zext":"sext"
  r=op("{o} {vty("i{v.w}",v.v)} {r} to {vty("i{w}",v.v)}")
 vc and not v.v?splat("i{w}",r):r
ks(v,w)=kast(v,w,v.v)
kfv(v,vc)=
 if v.k=="f" and v.cc and vc: return rep("double {v.r}")
 vc and not v.v?splat("double",v.r):v.r
ktof(v,vc)=
 if v.k=="f": return kfv(v,vc)
 if v.k=="0": return vc?"zeroinitializer":hexfl 0.
 if v.cc: return kfv(kf cfl v,vc)
 if v.v: seen 64
 w=v.v and v.w==64 and oVB==64?64:max(32,wd(v.lo,v.hi))
 T="i{w}"
 r=op("sitofp {vty(T,v.v)} {ks(v,w)} to {vty("double",v.v)}")
 vc and not v.v?splat("double",r):r
# truth value as an i1 reference
ktob(v,vc)=
 r=""
 c=-1
 if v.k=="0": c=0
 elif v.k=="f" and not v.cc: r=op(v.v?"fcmp une {vty("double",1)} {v.r}, zeroinitializer":"fcmp une double {v.r}, {hexfl 0.}")
 elif v.cc: c=cbo v
 elif v.k=="b": r=v.r
 elif v.lo>0 or v.hi<0: c=1
 else:
  w=v.w?v.w:64
  r=op("icmp ne {vty("i{w}",v.v)} {ks(v,w)}, {v.v?"zeroinitializer":"0"}")
 if c>=0: return vc?rep("i1 {c}"):c?"true":"false"
 vc and not v.v?splat("i1",r):r
ktrue()=ktob(kb 1,1)
kbo(v)=
 if v.k=="0": return kb 0
 if v.cc or v.k=="i" and (v.lo>0 or v.hi<0): return kb(v.cc?cbo v:1)
 v.k=="b"?v:q0("b",ktob(v,v.v),1,v.v,0,1)
# --- variables
ksty(n,vc)=
 if n in xVT and xVT[n].f: return "double",64
 w=n in xVT?wd(xVT[n].lo,xVT[n].hi):8
 w=max(w,vc?xLW:32)
 "i{w}",w
kstore(n,v)=
 kjoin(n,v)
 vc=xW>0
 fst=not n in xVS
 ty,w=ksty(n,vc)
 T=vty(ty,vc)
 p=xs((vc?"%v.":"%s.")+n,T)
 if vc: xVS[n]=1
 r=ty=="double"?ktof(v,vc):kast(v,w,vc)
 if vc and xMK!="" and (not fst or xWM) and not n in xNF:
  r=op("select <{xW} x i1> {xMK}, {T} {r}, {T} {op("load {T}, ptr {p}")}")
  del(xCU,n)
 elif isi v and not xVT[n].f: xCU[n]=Rn(v.lo,v.hi)
 em "store {T} {r}, ptr {p}"
kload(n)=
 if n in xBI: return xBI[n]
 if not n in xVT: return qz()
 vc=n in xVS
 ty,w=ksty(n,vc)
 T=vty(ty,vc)
 p=xs((vc?"%v.":"%s.")+n,T)
 lo=rnl n
 hi=rnh n
 if ty!="double" and lo==hi: return ki lo
 r=op("load {T}, ptr {p}")
 if vc: seen(ty=="double"?w:wd(lo,hi))
 ty=="double"?q0("f",r,64,vc,0,0):q0("i",r,w,vc,lo,hi)
# --- arithmetic
kew(vc,a,b,c,d,e,f)=
 w=max(wd(a,b),wd(c,d),wd(e,f))
 if not vc: return max(w,32)
 seen w
 max(w,xLW)
kem(ins,a,b,lo,hi,nsw,w0,vc,want)=
 if lo==hi: return ki lo
 w=max(w0?w0:kew(vc,a.lo,a.hi,b.lo,b.hi,lo,hi),vc?8:want)
 r=op("{ins}{nsw?" nsw":""} {vty("i{w}",vc)} {kast(a,w,vc)}, {kast(b,w,vc)}")
 q0("i",r,w,vc,lo,hi)
intr(f,x,vc)=
 T=vty("double",vc)
 kca(T,"llvm.{f}.{vc?"v{xW}f64":"f64"}",["{T} {x}"])
KFOP={"+":"fadd","-":"fsub","*":"fmul","/":"fdiv"}
kfar(o,a,b,vc,fast)=
 if a.cc and b.cc and not ((o=="/" or o=="//" or o=="%") and cfl b==0.):
  x=cfl a
  y=cfl b
  return kf(o=="+"?x+y:o=="-"?x-y:o=="*"?x*y:o=="/"?x/y:o=="//"?floor(x/y):x-floor(x/y)*y)
 X=ktof(a,vc)
 Y=ktof(b,vc)
 T=vty("double",vc)
 fm=o=="*"?"contract":o=="/"?xIN?"arcp":"":fast
 if vc: seen 64
 if o=="/" and vc and xIN and oVB==64 and xW%8==0 and b.k=="i" and (b.lo>0 or b.hi<0): return q0("f",fdiv8(X,Y),64,vc,0,0)
 if o in KFOP: return q0("f",op("{KFOP[o]} {fm} {T} {X}, {Y}"),64,vc,0,0)
 q=op("fdiv {T} {X}, {Y}")
 q=intr("floor",q,vc)
 if o=="//": return q0("f",q,64,vc,0,0)
 if o=="%": return q0("f",op("fsub {T} {X}, {op("fmul {T} {q}, {Y}")}"),64,vc,0,0)
 kno()
sx64(v,vc)=
 r=kast(v,64,vc)
 if v.cc: return r
 T=vty("i64",vc)
 sh=rep "i64 32"
 op("ashr {T} {op("shl {T} {r}, {sh}")}, {sh}")
kar(o,a,b,want,fast)=
 global xOV,xWL,xWH
 if a.k=="0" or b.k=="0": return qz()
 vc=a.v or b.v
 if o=="**": return kpow(a,b)
 if o=="/" or a.k=="f" or b.k=="f": return kfar(o,a,b,vc,fast)
 if a.cc and b.cc:
  x=a.ci
  y=b.ci
  if (o=="//" or o=="%") and y==0 or (o=="<<" or o==">>") and (y<0 or y>63): return kno()
  if y==-1 and (o=="//" or o=="%"): return ki(o=="%"?0:-x)
  return ki(o=="+"?x+y:o=="-"?x-y:o=="*"?x*y:o=="//"?x//y:o=="%"?x%y:o=="&"?x&y:o=="|"?x|y:o=="^"?x^y:o=="<<"?x<<y:x>>y)
 xOV=0
 lo=IMIN
 hi=IMAX
 if o=="+" or o=="-":
  p=o=="+"
  lo=p?oadd(a.lo,b.lo):osub(a.lo,b.hi)
  hi=p?oadd(a.hi,b.hi):osub(a.hi,b.lo)
  ok=not xOV
  if not ok:
   lo=IMIN
   hi=IMAX
  if a.st and not b.v or b.st and not a.v:
   r=q0("i","",0,1,lo,hi)
   r.st=a.st?a.st:p?b.st:-b.st
   r.base=kar(o,a.st?a.base:a,b.st?b.base:b,64,"")
   return r
  r=kem(p?"add":"sub",a,b,lo,hi,ok,0,vc,want)
  if a.ln!="" and b.ln=="":
   r.ln=a.ln
   r.la=sadd(a.la,p?b.lo:b.hi==IMIN?IMAX:-b.hi)
   r.lb=sadd(a.lb,p?b.hi:b.lo==IMIN?IMAX:-b.lo)
  elif b.ln!="" and a.ln=="" and p:
   r.ln=b.ln
   r.la=sadd(b.la,a.lo)
   r.lb=sadd(b.lb,a.hi)
  return r
 if o=="*":
  c=[omul(a.lo,b.lo),omul(a.lo,b.hi),omul(a.hi,b.lo),omul(a.hi,b.hi)]
  ok=not xOV
  if ok:
   lo=min c
   hi=max c
   if a==b or a.r!="" and a.r==b.r: lo=max(lo,0)
  if vc and xLW==64 and wd(a.lo,a.hi)<=32 and wd(b.lo,b.hi)<=32:
   seen wd(lo,hi)
   return q0("i",op("mul nsw {vty("i64",vc)} {sx64(a,vc)}, {sx64(b,vc)}"),64,vc,lo,hi)
  return kem("mul",a,b,lo,hi,ok,0,vc,want)
 if o=="//" or o=="%": return kdiv(o,a,b,want,vc)
 if o=="&":
  if a.k=="b" and b.k=="b": return q0("b",op("and {vty("i1",vc)} {ktob(a,vc)}, {ktob(b,vc)}"),1,vc,0,1)
  if a.lo>=0 or b.lo>=0:
   lo=0
   hi=a.lo<0?b.hi:b.lo<0?a.hi:min(a.hi,b.hi)
  else:
   lo=-(1<<bl max(0,~min(a.lo,b.lo)))
   hi=max(a.hi,b.hi)
  return kem("and",a,b,lo,hi,0,0,vc,want)
 if o=="|" or o=="^":
  if a.lo>=0 and b.lo>=0:
   lo=0
   hi=(1<<bl max(a.hi,b.hi))-1
  else:
   n=max(bl max(a.lo<0?~a.lo:0,b.lo<0?~b.lo:0),bl max(a.hi,0),bl max(b.hi,0))
   lo=-(1<<n)
   hi=(1<<n)-1
  return kem(o=="|"?"or":"xor",a,b,lo,hi,0,0,vc,want)
 if o=="<<":
  if b.lo>=0 and b.hi<64:
   lo=min(oshl(a.lo,b.lo),oshl(a.lo,b.hi))
   hi=max(oshl(a.hi,b.lo),oshl(a.hi,b.hi))
   if xOV:
    lo=IMIN
    hi=IMAX
  return kem("shl",a,b,lo,hi,0,0,vc,want)
 if o==">>":
  if b.lo>=0 and b.hi<64:
   lo=min(a.lo>>b.lo,a.lo>>b.hi)
   hi=max(a.hi>>b.lo,a.hi>>b.hi)
  else:
   lo=min(a.lo,0)
   hi=max(a.hi,0)
  return kem("ashr",a,b,lo,hi,0,kew(vc,a.lo,a.hi,b.lo,b.hi,lo,hi),vc,want)
 kno()
small24(v)=v.lo>=-(1<<24) and v.hi<=1<<24
kdiv(o,a,b,want,vc)=
 global xWL,xWH
 md=o=="%"
 if b.cc and b.ci>0 and (b.ci&(b.ci-1))==0:
  k=bl b.ci-1
  if not md: return kem("ashr",a,ki k,a.lo>>k,a.hi>>k,0,0,vc,want)
  if a.lo>=0 and a.hi<b.ci: return a
  return kem("and",a,ki(b.ci-1),0,b.ci-1,0,0,vc,want)
 if md and xWR!="" and a.ln==xWR and b.cc and b.ci==xWN:
  xWL=max(xWL,-a.la)
  xWH=max(xWH,a.lb)
 if md and a.lo>=0 and a.hi<b.lo: return a
 if md and b.cc and a.lo>=-b.ci and a.hi<smul(2,b.ci):                    # wraps at most once
  r=a
  if a.hi>=b.ci: r=ksel(kcm(">=",r,b),kar("-",r,b,8,""),r)
  if a.lo<0: r=ksel(kcm("<",a,ki 0),kar("+",a,b,8,""),r)
  if r.st: return r
  return q0("i",r.r,r.w,r.v,0,b.ci-1)
 lo=IMIN
 hi=IMAX
 if b.lo>=0:
  lo=0
  hi=max(b.hi-1,0)
 if not md:
  if b.lo>0:
   lo=min(a.lo//b.lo,a.lo//b.hi)
   hi=max(a.hi//b.lo,a.hi//b.hi)
  elif b.lo>=0:
   lo=min(a.lo,0)
   hi=max(a.hi,0)
  else:
   lo=IMIN
   hi=IMAX
 elif a.lo>=0 and b.lo>=0: hi=min(hi,a.hi)
 cn=b.cc and a.lo>=0
 if vc and xLW<=32 and small24 a and small24 b and not cn:                 # quotient via f32, remainder exact by fma, then one correction step
  A="<{xW} x float>"
  J="<{xW} x i32>"
  seen 32
  xi=kast(a,32,1)
  yi=kast(b,32,1)
  x=op("sitofp {J} {xi} to {A}")
  y=op("sitofp {J} {yi} to {A}")
  q=kca(A,"llvm.floor.v{xW}f32",["{A} {op("fdiv {A} {x}, {y}")}"])
  nq=op("fneg {A} {q}")
  r_=op("fptosi {A} {kca(A,"llvm.fma.v{xW}f32",["{A} {nq}","{A} {y}","{A} {x}"])} to {J}")
  z_=op("and <{xW} x i1> {op("icmp ne {J} {r_}, zeroinitializer")}, {op("icmp slt {J} {op("xor {J} {r_}, {yi}")}, zeroinitializer")}")
  if md: return q0("i",op("select <{xW} x i1> {z_}, {J} {op("add {J} {r_}, {yi}")}, {J} {r_}"),32,1,lo,hi)
  return q0("i",op("add {J} {op("fptosi {A} {q} to {J}")}, {op("sext <{xW} x i1> {z_} to {J}")}"),32,1,lo,hi)
 if vc and wd(a.lo,a.hi)<=32 and wd(b.lo,b.hi)<=32 and not cn:             # by way of doubles, exact for 32 bit
  T=vty("double",1)
  seen 64
  x=ktof(a,1)
  y=ktof(b,1)
  q=intr("floor",op("fdiv {T} {x}, {y}"),1)
  if md: q=op("fsub {T} {x}, {op("fmul {T} {q}, {y}")}")
  w=max(kew(1,lo,hi,0,0,0,0),32)
  return q0("i",op("fptosi {T} {q} to <{xW} x i{w}>"),w,1,lo,hi)
 if a.lo>=0 and b.lo>=0: return kem(md?"urem":"udiv",a,b,lo,hi,0,0,vc,want)
 w=kew(vc,a.lo,a.hi,b.lo,b.hi,lo,hi)
 T=vty("i{w}",vc)
 x=kast(a,w,vc)
 y=kast(b,w,vc)
 m=op("srem {T} {x}, {y}")
 z=vc?"zeroinitializer":"0"
 ng=op("and {vty("i1",vc)} {op("icmp ne {T} {m}, {z}")}, {op("icmp slt {T} {op("xor {T} {m}, {y}")}, {z}")}")
 g=md?op("select {vty("i1",vc)} {ng}, {T} {op("add {T} {m}, {y}")}, {T} {m}"):op("add {T} {op("sdiv {T} {x}, {y}")}, {op("sext {vty("i1",vc)} {ng} to {T}")}")
 q0("i",g,w,vc,lo,hi)
# pipelined x/y for a proven non-zero integer divisor inside a sum: estimate, cubic refinement, residual correction
fma8(a,b,c)=
 T="<{xW} x double>"
 kca(T,"llvm.fma.v{xW}f64",["{T} {a}","{T} {b}","{T} {c}"])
fneg8(a)=op("fneg <{xW} x double> {a}")
fdiv8(x,y)=
 n=xW//8
 Z="<8 x double>"
 T="<{xW} x double>"
 one=kfv(kf 1.,1)
 ps=nos()
 for i<n:
  c=n==1?y:op("shufflevector {T} {y}, {T} poison, <8 x i32> <{[j<8: "i32 {8*i+j}"].join(", ")}>")
  ps.push(kca(Z,"llvm.x86.avx512.rcp14.pd.512",["{Z} {c}","{Z} zeroinitializer","i8 -1"]))
 w=8
 while len ps>1:
  ps=[i<len ps//2: op("shufflevector <{w} x double> {ps[2*i]}, <{w} x double> {ps[2*i+1]}, <{2*w} x i32> <{[j<2*w: "i32 {j}"].join(", ")}>")]
  w*=2
 r=ps[0]
 e=fma8(fneg8 y,r,one)
 r=fma8(r,fma8(e,e,e),r)
 q=op("fmul {T} {x}, {r}")
 fma8(fma8(fneg8 q,y,x),r,q)
kpow(a,b)=
 if not b.cc: return kno()
 if cfl b==.5: return q0("f",intr("sqrt",ktof(a,a.v),a.v),64,a.v,0,0)
 if cfl b!=floor cfl b: return kno()
 n=cint b
 inv=n<0
 if a.cc: return inv or a.cc==2?kf(cfl(a)**float(n)):ki(a.ci**n)
 n=abs n
 r=ki 1
 h=0
 q=a
 while n:
  if n&1:
   r=h?kar("*",r,q,8,""):q
   h=1
  n>>=1
  if n: q=kar("*",q,q,8,"")
 inv?kar("/",kf 1.,r,8,""):r
kcm(o,a,b)=
 if a.k=="0" or b.k=="0": return kb 0
 vc=a.v or b.v
 if a.k=="f" or b.k=="f":
  if a.cc and b.cc:
   x=cfl a
   y=cfl b
   return kb(o=="=="?x==y:o=="!="?x!=y:o=="<"?x<y:o=="<="?x<=y:o==">"?x>y:x>=y)
  if vc: seen 64
  return q0("b",op("fcmp {CMPF[o]} {vty("double",vc)} {ktof(a,vc)}, {ktof(b,vc)}"),1,vc,0,1)
 eq=a.lo==a.hi and a.hi==b.lo and b.lo==b.hi
 ne=a.hi<b.lo or a.lo>b.hi
 if o=="<"?a.hi<b.lo:o=="<="?a.hi<=b.lo:o==">"?a.lo>b.hi:o==">="?a.lo>=b.hi:o=="=="?eq:ne: return kb 1
 if o=="<"?a.lo>=b.hi:o=="<="?a.lo>b.hi:o==">"?a.hi<=b.lo:o==">="?a.hi<b.lo:o=="=="?ne:eq: return kb 0
 w=kew(vc,a.lo,a.hi,b.lo,b.hi,0,0)
 q0("b",op("icmp {CMPI[o]} {vty("i{w}",vc)} {kast(a,w,vc)}, {kast(b,w,vc)}"),1,vc,0,1)
ksel(c,a,b)=
 if c.cc: return c.ci?a:b
 if a.k=="0": return b
 if b.k=="0": return a
 vc=c.v or a.v or b.v
 S_="{vty("i1",c.v)} {c.r}"
 if a.k=="f" or b.k=="f":
  T=vty("double",vc)
  return q0("f",op("select  {S_}, {T} {ktof(a,vc)}, {T} {ktof(b,vc)}"),64,vc,0,0)
 if a.k=="b" and b.k=="b":
  T=vty("i1",vc)
  return q0("b",op("select {S_}, {T} {ktob(a,vc)}, {T} {ktob(b,vc)}"),1,vc,0,1)
 lo=min(a.lo,b.lo)
 hi=max(a.hi,b.hi)
 w=kew(vc,lo,hi,0,0,0,0)
 T=vty("i{w}",vc)
 q0("i",op("select {S_}, {T} {kast(a,w,vc)}, {T} {kast(b,w,vc)}"),w,vc,lo,hi)
kmm(mx,a,b)=
 if a.k=="0": return b
 if b.k=="0": return a
 vc=a.v or b.v
 if a.k=="f" or b.k=="f":
  T=vty("double",vc)
  x=ktof(a,vc)
  y=ktof(b,vc)
  c=op("fcmp nnan nsz {mx?"ogt":"olt"} {T} {x}, {y}")
  return q0("f",op("select nnan nsz {vty("i1",vc)} {c}, {T} {x}, {T} {y}"),64,vc,0,0)
 lo=mx?max(a.lo,b.lo):min(a.lo,b.lo)
 hi=mx?max(a.hi,b.hi):min(a.hi,b.hi)
 if a.lo>=b.hi and (a.v or not b.v): return mx?a:b
 if b.lo>=a.hi and (b.v or not a.v): return mx?b:a
 w=kew(vc,a.lo,a.hi,b.lo,b.hi,0,0)
 T=vty("i{w}",vc)
 q0("i",kca(T,"llvm.s{mx?"max":"min"}.{vc?"v{xW}":""}i{w}",["{T} {kast(a,w,vc)}","{T} {kast(b,w,vc)}"]),w,vc,lo,hi)
# mask and condition, safe when the condition is computed from finished lanes
land(m,c)=m==""?c:op("select <{xW} x i1> {m}, <{xW} x i1> {c}, <{xW} x i1> zeroinitializer")
knot(c)=op("xor <{xW} x i1> {c}, {ktrue()}")
# --- flow facts
lim(n,lo,hi)=
 if n in xBI:
  b=xBI[n]
  if b.k=="i" and not b.cc:
   q=copy1 b
   q.lo=max(b.lo,lo)
   q.hi=max(q.lo,min(b.hi,hi))
   xBI[n]=q
 elif n in xVT and not xVT[n].f:
  a=max(rnl n,lo)
  xCU[n]=Rn(a,max(min(rnh n,hi),a))
copy1(b)=Q(b.k,b.r,b.w,b.v,b.lo,b.hi,b.cc,b.ci,b.cf,b.st,b.base,b.ln,b.la,b.lb)
NEG={"<":">=","<=":">",">":"<=",">=":"<","==":"!=","!=":"=="}
SWP={"<":">",">":"<","<=":">=",">=":"<=","==":"==","!=":"!="}
kfact1(x,o,y)=
 if x.k!="var" or x.s in GA: return
 z=dsv()
 v=kx(y,8)
 drs z
 if not isi v: return
 n=x.s
 if o=="<": lim(n,IMIN,sadd(v.hi,-1))
 if o=="<=": lim(n,IMIN,v.hi)
 if o==">": lim(n,sadd(v.lo,1),IMAX)
 if o==">=": lim(n,v.lo,IMAX)
 if o=="==": lim(n,v.lo,v.hi)
 if o=="!=" and v.cc:
  z=dsv()
  w=kload n
  drs z
  if w.k=="i" and w.lo==v.ci: lim(n,sadd(v.ci,1),IMAX)
  elif w.k=="i" and w.hi==v.ci: lim(n,IMIN,sadd(v.ci,-1))
kfacts(c,pos)=
 if c.k=="un" and c.s=="not":
  kfacts(c.a[1],not pos)
  return
 if c.k=="bin" and c.s==(pos?"and":"or"):
  kfacts(c.a[1],pos)
  kfacts(c.a[2],pos)
  return
 if c.k=="var" and pos and not c.s in GA:
  z=dsv()
  v=kload c.s
  drs z
  if v.k=="i" and v.lo==0: lim(c.s,1,IMAX)
 if c.k=="bin" and c.s in NEG:
  o=pos?c.s:NEG[c.s]
  kfact1(c.a[1],o,c.a[2])
  kfact1(c.a[2],SWP[o],c.a[1])
# --- expressions
isnum(q,n)=q.k=="num" and q.f==float n
# names a statement list assigns
kasg(b,r)=
 for st in b:
  if st.k=="set": for n in st.a[0].a: r[n.s]=1
  elif st.k=="while": _=kasg(st.a[1].a,r)
  elif st.k=="if":
   _=kasg(st.a[1].a,r)
   _=kasg(st.a[2].a,r)
 r
without(cu,asg)=
 r={"":Rn(0,0)}
 for k,v in cu: if not k in asg: r[k]=v
 r
kx(x,want)=
 global xCU,xLA
 k=x.k
 if xBAD: return qz()
 if k=="num": return x.s=="f"?kf x.f:ki x.i
 if k=="var": return kload x.s
 if k=="bin":
  o=x.s
  if o=="and" or o=="or": return klog(o,x.a[1],x.a[2])
  w=o=="+" or o=="-" or o=="*"?want:8
  a=kx(x.a[1],w)
  b=kx(x.a[2],w)
  return o in NEG?kcm(o,a,b):kar(o,a,b,want,"")
 if k=="un":
  v=kx(x.a[1],8)
  if x.s=="-": return v.k!="f"?kar("-",ki 0,v,8,""):kar("*",kf(-1.),v,8,"")
  if x.s=="~": return kar("^",v,ki(-1),8,"")
  v=kbo v
  if v.cc: return kb(not v.ci)
  return q0("b",op("xor {vty("i1",v.v)} {v.r}, {ktob(kb 1,v.v)}"),1,v.v,0,1)
 if k=="cond": return kcond x
 if k=="nary":
  l=x.a[1].a
  r=kx(l[0],8)
  for y in l[1:]:
   b=kx(y,8)
   r=x.s=="min" or x.s=="max"?kmm(x.s=="max",r,b):kar(x.s=="sum"?"+":"*",r,b,8,"")
  return r
 if k=="fn": return kfn(x.s,x.a[1])
 if k=="dim": return kdim(x.a[0].s,x.i)
 if k=="bound": return kbnd(x.a[0],x.i)
 if k=="block":
  l=x.a[0].a
  sv=copy xCU
  la=xLA
  t=l[len l-1]
  kstms(l[:-1],t)
  r=kx(t.a[0].a[0],want)
  xCU=without(sv,kasg(l,{"":1}))
  xLA=la
  return r
 if k=="red": return kred x
 if k=="idx": return kidx x
 kno()
isq(v)=int sqrt float v+1
kbnd(e,fl_)=
 if fl_ and xW and xLW<=32 and e.k=="fn" and e.s=="sqrt":                   # exact integer square root in f32 lanes
  v=kx(e.a[1],8)
  if v.v and v.k=="i" and v.lo>=0 and v.hi<=1<<24:
   A="<{xW} x float>"
   J="<{xW} x i32>"
   seen 32
   r=ks(v,32)
   h=op("fptosi {A} {kca(A,"llvm.sqrt.v{xW}f32",["{A} {op("sitofp {J} {r} to {A}")}"])} to {J}")
   c=op("icmp sgt {J} {op("mul {J} {h}, {h}")}, {r}")
   return q0("i",op("add {J} {h}, {op("sext <{xW} x i1> {c} to {J}")}"),32,1,0,isq v.hi)
 v=kx(e,8)
 if v.k!="f": return v
 f=intr(fl_?"floor":"ceil",ktof(v,v.v),v.v)
 z=dsv()
 lo,hi=kfb e
 drs z
 if v.v: seen 64
 q0("i",op("fptosi {vty("double",v.v)} {f} to {vty("i64",v.v)}"),64,v.v,lo,hi)
# range of a rounded float expression
kfb(x)=
 if x.k=="fn" and x.s=="sqrt" or x.k=="bin" and x.s=="**" and x.a[2].k=="num" and x.a[2].f==.5:
  v=kx(x.a[1],8)
  if isi v and v.lo>=0: return 0,isq v.hi
 if x.k=="bin" and x.s=="/":
  a=kx(x.a[1],8)
  b=kx(x.a[2],8)
  if isi a and isi b and a.lo>=0 and b.lo>0: return a.lo//b.hi,sadd(a.hi//b.lo,1)
 IMIN,IMAX
simple(x)=
 for n in walk x:
  if n.k=="idx" or n.k=="red" or n.k=="block" or n.k=="fn" and n.s!="sqrt" or n.k=="bin" and (n.s=="//" or n.s=="%") and n.a[2].k!="num": return 0
 1
klog(o,l,r)=
 global xMK,xCU,xBI
 an=o=="and"
 a=kbo kx(l,8)
 if a.cc: return a.ci==an?kbo kx(r,8):a
 sv=copy xCU
 sb=copy xBI
 kfacts(l,an)
 if a.v or xW:
  m=xMK
  c=ktob(a,1)
  if not simple r: xMK=land(m,an?c:knot c)
  b=kbo kx(r,8)
  xMK=m
  xCU=sv
  xBI=sb
  d=ktob(b,1)
  z=ktob(kb(not an),1)
  T="<{xW} x i1>"
  return q0("b",op("select {T} {c}, {T} {an?d:z}, {T} {an?z:d}"),1,1,0,1)
 if simple r:
  b=kbo kx(r,8)
  xCU=sv
  xBI=sb
  if b.cc: return an?b.ci?a:kb 0:b.ci?kb 1:a
  return q0("b",op("select i1 {a.r}, i1 {an?b.r:"true"}, i1 {an?"false":b.r}"),1,0,0,1)
 A=lab()
 B=lab()
 f=BLK
 br(a.r,an?A:B,an?B:A)
 lbl A
 b=kbo kx(r,8)
 g=BLK
 q=ktob(b,b.v)
 jmp B
 lbl B
 xCU=sv
 xBI=sb
 q0("b",op("phi i1 [ {an?"false":"true"}, %{f} ], [ {q}, %{g} ]"),1,0,0,1)
kbra(c,pos,x,mask)=
 global xMK,xCU,xBI
 sv=copy xCU
 sb=copy xBI
 m=xMK
 kfacts(c,pos)
 if mask!="": xMK=land(m,mask)
 r=kx(x,8)
 xCU=sv
 xBI=sb
 xMK=m
 r
kcond(x)=
 c=kbo kx(x.a[0],8)
 y=x.a[1]
 z=x.a[2]
 if c.cc: return kx(c.ci?y:z,8)
 if xW:
  q=ktob(c,1)
  n=knot q
  a=kbra(x.a[0],1,y,simple y?"":q)
  b=kbra(x.a[0],0,z,simple z?"":n)
  return ksel(c,a,b)
 if simple y and simple z:
  a=kbra(x.a[0],1,y,"")
  b=kbra(x.a[0],0,z,"")
  return ksel(c,a,b)
 A=lab()
 B=lab()
 E=lab()
 key="cond.{x.id}"
 br(c.r,A,B)
 lbl A
 a=kbra(x.a[0],1,y,"")
 kjoin(key,a)
 kput(key,a,0)
 jmp E
 lbl B
 b=kbra(x.a[0],0,z,"")
 kjoin(key,b)
 kput(key,b,0)
 jmp E
 lbl E
 r=kget(key,0)
 if r.k=="i" and isi a and isi b:
  r.lo=min(a.lo,b.lo)
  r.hi=max(a.hi,b.hi)
 r
# anonymous slots
kput(key,v,vc)=
 ty,w=ksty(key,vc)
 T=vty(ty,vc)
 p=xs("%x."+key+(xW?".v":""),T)
 em("store {T} {ty=="double"?ktof(v,vc):kast(v,w,vc)}, ptr {p}")
kget(key,vc)=
 if not key in xVT: return qz()
 ty,w=ksty(key,vc)
 T=vty(ty,vc)
 p=xs("%x."+key+(xW?".v":""),T)
 r=op("load {T}, ptr {p}")
 ty=="double"?q0("f",r,64,vc,0,0):q0("i",r,w,vc,xVT[key].lo,xVT[key].hi)
kfn(f,x)=
 v=kx(x,8)
 if v.k=="0": return v
 if f=="sqrt":
  if v.cc: return kf sqrt cfl v
  if v.v: seen 64
  return q0("f",intr("sqrt",ktof(v,v.v),v.v),64,v.v,0,0)
 if f=="float":
  q=q0("f",ktof(v,v.v),64,v.v,0,0)
  if v.cc:
   q.cc=2
   q.cf=cfl v
  return q
 if f=="int" or f=="floor":
  if v.k!="f": return v
  r=ktof(v,v.v)
  if f=="floor": r=intr("floor",r,v.v)
  z=dsv()
  lo,hi=kfb x
  drs z
  if v.v: seen 64
  return q0("i",op("fptosi {vty("double",v.v)} {r} to {vty("i64",v.v)}"),64,v.v,lo,hi)
 if f=="abs":
  if v.k=="f": return q0("f",intr("fabs",ktof(v,v.v),v.v),64,v.v,0,0)
  return v.lo<0?kmm(1,v,kar("-",ki 0,v,8,"")):v
 if f=="ones":
  w=v.k=="i" and v.w>=32?v.w:32
  T=vty("i{w}",v.v)
  return q0("i",kca(T,"llvm.ctpop.{v.v?"v{xW}":""}i{w}",["{T} {ks(v,w)}"]),w,v.v,0,64)
 kno()
# --- arrays
kdim(a,d)=
 if not a in GA: return kno()
 g=GA[a]
 g.dims[d]>=0?ki g.dims[d]:q0("i","%d.{g.n}.{d}",64,0,0,1<<32)
# cells of the table being computed, by the distance o = 2*rows+columns
offs(ix)=
 r=0
 for d,q in ix:
  v=xRG[d].s
  o=9
  if q.k=="var" and q.s==v: o=0
  elif q.k=="bin" and q.s=="-" and q.a[1].k=="var" and q.a[1].s==v and isnum(q.a[2],1): o=1
  r=r*2+o
 r
kcell(ix)=
 if xRC<3: return q0("i","%q",32,0,0,xRC==1?1:1<<20)
 o=offs ix
 if xRC==4:
  g=op("getelementptr {xTY}, ptr {o==3?xP2:xP1}, i64 {ks(kar("-",xRR,ki(o>>1),64,""),64)}")
  B=xRW==16?32700:xRW==32?(1<<31)-(1<<10):IMAX
  return q0("i",op("load <{xW} x {xTY}>, ptr {g}, align {xRW//8}"),xRW,1,-B,B)
 if o==2 and xUP=="": return kno()
 r=o==2?xUP:op("load {xTY}, ptr {o==1?xLF:xDG}, align {xRW//8}")
 t=xVT[xWV]
 xTY=="double"?q0("f",r,64,0,0,0):q0("i",r,xRW,0,t.lo,t.hi)
kidx(x)=
 a=x.a[0].s
 if a=="$last": return xRC?kcell x.a[1].a:kno()
 ix=[xBI[""]][:0]
 for d,q in x.a[1].a:
  if q.k=="num" and q.s!="f" and q.i<0: v=kar("+",kdim(a,d),ki q.i,64,"")
  else: v=kx(q,64)
  if v.k=="f": return kno()
  if v.k=="0": v=ki 0
  ix.push(v)
 kald(a,ix)
klin(a,ix)=
 r=ix[0]
 for d in 1..len ix: r=kar("+",kar("*",r,kdim(a,d),64,""),ix[d],64,"")
 r
kwrap(g,r,vc)=
 if g.ty=="double": return q0("f",r,64,vc,0,0)
 w=g.w
 if g.u:
  nw=max(wd(g.lo,g.hi),vc?xLW:8)
  if nw>w: return q0("i",op("zext {vty(g.ty,vc)} {r} to {vty("i{nw}",vc)}"),nw,vc,g.lo,g.hi)
 q0("i",r,w,vc,g.lo,g.hi)
kald(a,ix)=
 g=GA[a]
 ty=g.ty
 i=klin(a,ix)
 p="%p."+g.n
 al="align {g.w//8}"
 if xBAD: return qz()
 if not i.v: return kwrap(g,op("load {ty}, ptr {op("getelementptr {ty}, ptr {p}, i64 {ks(i,64)}")}, {al}{acc()}"),0)
 T=vty(ty,1)
 e=ty=="double"?"f64":ty
 seen(ty!="double"?wd(g.lo,g.hi):64)
 if i.st==1 or i.st==-1:
  b=i.st==1?i.base:kar("-",i.base,ki(xW-1),64,"")
  q=op("getelementptr {ty}, ptr {p}, i64 {ks(b,64)}")
  rev="<"+[j<xW: "i32 {xW-1-j}"].join(", ")+">"
  r=""
  if xMK!="" and not xPD:
   m=i.st==1?xMK:op("shufflevector <{xW} x i1> {xMK}, <{xW} x i1> poison, <{xW} x i32> {rev}")
   r=kca(T,"llvm.masked.load.v{xW}{e}.p0",["ptr {q}","i32 {g.w//8}","<{xW} x i1> {m}","{T} zeroinitializer"])
  else: r=op("load {T}, ptr {q}, {al}")
  if i.st==-1: r=op("shufflevector {T} {r}, {T} poison, <{xW} x i32> {rev}")
  return kwrap(g,r,1)
 seen 64
 q=op("getelementptr {ty}, ptr {p}, <{xW} x i64> {kast(i,64,1)}")
 kwrap(g,kca(T,"llvm.masked.gather.v{xW}{e}.v{xW}p0",["<{xW} x ptr> {q}","i32 {g.w//8}","<{xW} x i1> {xMK!=""?xMK:ktrue()}","{T} zeroinitializer"]),1)
# store v at linear index i of the result
kast1(i,v)=
 g=GA["$out"]
 ty=g.ty
 vc=i.v
 p="%p."+g.n
 r=ty=="double"?ktof(v,vc):kast(v,g.w,vc)
 T=vty(ty,vc)
 al="align {g.w//8}"
 e=ty=="double"?"f64":ty
 if not vc:
  em("store {ty} {r}, ptr {op("getelementptr {ty}, ptr {p}, i64 {ks(i,64)}")}, {al}{acc()}")
  return
 if i.st==1:
  q=op("getelementptr {ty}, ptr {p}, i64 {ks(i.base,64)}")
  if xMK!="" and not xPD: kcv("llvm.masked.store.v{xW}{e}.p0",["{T} {r}","ptr {q}","i32 {g.w//8}","<{xW} x i1> {xMK}"])
  else: em "store {T} {r}, ptr {q}, {al}"
  return
 q=op("getelementptr {ty}, ptr {p}, <{xW} x i64> {kast(i,64,1)}")
 kcv("llvm.masked.scatter.v{xW}{e}.v{xW}p0",["{T} {r}","<{xW} x ptr> {q}","i32 {g.w//8}","<{xW} x i1> {xMK!=""?xMK:ktrue()}"])
# --- loops
kext(g)=
 lo=kbnd(g.a[1],1)
 hi=kbnd(g.a[2],g.i)
 st=g.a[3]==nil?ki 1:kx(g.a[3],8)
 if g.i: hi=kar("+",hi,ki 1,64,"")
 lo,hi,st
ktrip(g)=
 lo,hi,st=kext g
 if ceq(lo,0) and ceq(st,1): return hi.lo<0?kmm(1,hi,ki 0):hi
 n=kar("-",hi,lo,64,"")
 if not ceq(st,1): n=kar("//",kar("+",n,kar("-",st,ki 1,64,""),64,""),st,64,"")
 kmm(1,n,ki 0)
dtrip(g)=
 z=dsv()
 r=ktrip g
 drs z
 r
# counted loop with scalar bounds: the body goes between fib and fie
fib(a,b,st)=
 global TN
 lo=a
 hi=b
 if hi.k=="0":
  lo=ki 0
  hi=ki 1
 elif lo.k=="0": lo=ki 0
 f=Fi(0,"","","","","",ki 0,0)
 if lo.cc and hi.cc and cfl lo>=cfl hi: return f
 l=ks(lo,64)
 f.H=ks(hi,64)
 f.S=ks(st,64)
 TN+=1
 f.p=xs("%i{TN}","i64")
 _=lab()
 f.bd=lab()
 f.en=lab()
 em "store i64 {l}, ptr {f.p}"
 if lo.cc and hi.lo>cint lo: jmp f.bd
 else: br(op("icmp slt i64 {l}, {f.H}"),f.bd,f.en)
 lbl f.bd
 f.i=q0("i",op("load i64, ptr {f.p}"),64,0,lo.lo,max(lo.lo,sadd(hi.hi,-1)))
 f.nn=lo.lo>=0
 f.ok=1
 f
fie(f,md)=
 m=xW and md==""?nounr():md
 n=op("add {f.nn?"nuw ":""}nsw i64 {f.i.r}, {f.S}")
 em "store i64 {n}, ptr {f.p}"
 brm(op("icmp slt i64 {n}, {f.H}"),f.bd,f.en,m)
 lbl f.en
nounr()=
 a=len xMD
 xMD.push("!{a} = distinct !\{!{a}, !{a+1}\}")
 xMD.push("!{a+1} = !\{!\"llvm.loop.unroll.disable\"\}")
 ", !llvm.loop !{a}"
newgr()=
 a=len xMD
 xMD.push("!{a} = distinct !\{\}")
 xMD.push("!{a+1} = !\{!\"llvm.loop.parallel_accesses\", !{a}\}")
 xMD.push("!{a+2} = distinct !\{!{a+2}, !{a+1}\}")
 a
# loop nest around C; oi: index values, counted from zero, go to xCS
kloops(gs,C,oi,md)=
 global xMK,xCU,xBI
 if xBAD: return
 if len gs==0:
  krun C
  return
 g=gs[0]
 rest=gs[1:]
 lm=all x in rest: x.k=="if"
 if g.k=="if":
  c=kbo kx(g.a[0],8)
  sv=copy xCU
  sb=copy xBI
  kfacts(g.a[0],1)
  if xW:
   m=xMK
   if not c.cc or not c.ci: xMK=land(m,ktob(c,1))
   kloops(rest,C,oi,md)
   xMK=m
  elif c.cc:
   if c.ci: kloops(rest,C,oi,md)
   else:
    z=dsv()
    kloops(rest,C,oi,md)
    drs z
  else:
   A=lab()
   B=lab()
   br(c.r,A,B)
   lbl A
   kloops(rest,C,oi,md)
   jmp B
   lbl B
  xCU=sv
  xBI=sb
  return
 if g.k=="each":
  a=g.a[1].s
  sv_=copy xBI
  n=ki 1
  for d in 0..len GA[a].dims: n=kar("*",n,kdim(a,d),64,"")
  f=fib(ki 0,n,ki 1)
  if f.ok:
   xBI[g.a[0].a[0].s]=kald1(a,f.i)
   kloops(rest,C,oi,md)
   fie(f,lm?md:"")
  xBI=sv_
  return
 lo,hi,st=kext g
 if lo.k=="0": lo=ki 0
 if hi.k=="0": hi=ki 1
 if lo.v or hi.v:                                                          # bounds differ per lane: iterate the hull under a mask
  if not ceq(st,1):
   _=kno()
   return
  x=q0("i",hull(lo,"min"),64,0,lo.lo,lo.hi)
  y=q0("i",hull(hi,"max"),64,0,hi.lo,hi.hi)
  f=fib(x,y,st)
  if f.ok:
   m=xMK
   c=kcm("<",f.i,hi)
   if lo.v: c=q0("b",op("and <{xW} x i1> {ktob(c,1)}, {ktob(kcm(">=",f.i,lo),1)}"),1,1,0,1)
   xMK=land(m,ktob(c,1))
   xBI[g.s]=f.i
   kloops(rest,C,oi,md)
   xMK=m
   fie(f,"")
  return
 sw=copy xBI
 f=fib(lo,hi,st)
 if f.ok:
  xBI[g.s]=f.i
  if oi:
   z_=ceq(lo,0)?f.i:kar("-",f.i,lo,64,"")
   xCS.push(ceq(st,1)?z_:kar("//",z_,st,64,""))
  kloops(rest,C,oi,md)
  if oi: _=pop xCS
  fie(f,lm?md:"")
 xBI=sw
hull(v,k)=v.v?kca("i64","llvm.vector.reduce.s{k}.v{xW}i64",["<{xW} x i64> {ks(v,64)}"]):ks(v,64)
# element i of an array of any rank
kald1(a,i)=
 g=GA[a]
 if len g.dims==1: return kald(a,[i])
 r=op("load {g.ty}, ptr {op("getelementptr {g.ty}, ptr %p.{g.n}, i64 {ks(i,64)}")}, align {g.w//8}{acc()}")
 if g.ty=="double": return q0("f",r,64,0,0,0)
 w=g.w
 n=wd(g.lo,g.hi)
 if g.u and n>w: return q0("i",op("zext {g.ty} {r} to i{n}"),n,0,g.lo,g.hi)
 q0("i",r,w,0,g.lo,g.hi)
# all values of a loop nest with constant bounds, at most 32: leaves the last ones bound, returns their number or -1
cnest(gs,n)=
 if len gs==0: return n<32?n+1:-1
 g=gs[0]
 if g.k!="rng": return -1
 z=dsv()
 lo,hi,st=kext g
 drs z
 if not lo.cc or not hi.cc or not st.cc or cint hi-cint lo>32*cint st: return -1
 r=n
 i=cint lo
 while i<cint hi:
  xBI[g.s]=ki i
  r=cnest(gs[1:],r)
  if r<0: return -1
  i+=cint st
 r
flatk(gs,b)=
 global xBI
 sv=copy xBI
 r=cnest(gs,0)>0
 if r: r=not dyn b
 xBI=sv
 r
# does x contain a loop whose trip count is not a small constant?
dyn(x)=
 for n in walk x:
  if n.k=="while": return 1
  if n.k=="red": if not ksmall n: return 1
 0
ksmall(x)=
 n=1
 for g in x.a[1].a:
  if g.k=="if": continue
  if g.k!="rng": return 0
  t=dtrip g
  if not t.cc: return 0
  n=smul(n,max(cint t,1))
 n<=16
lastg(gs)=max(i,g in gs,g.k!="if": i)
kuse(gs,b)=
 if xW or oVB<16: return 0
 j=lastg gs
 g=gs[j]
 if g.k!="rng": return 0
 if g.a[3]!=nil: if not isnum(g.a[3],1): return 0
 q=L([b]+gs[j+1:])
 dyn q and pays q
# divergent loops and integer work only profit from lanes if the target has the instructions
pays(x)=
 if oVB!=16: return 1
 lp=0
 dv=0
 fl_=0
 for n in walk x:
  if n.k=="while": lp=1
  if n.k=="bin" and (n.s=="%" or n.s=="//") and n.a[2].k!="num": dv=1
  if n.k=="num" and n.s=="f" or n.k=="bin" and n.s=="/" or n.k=="fn" and (n.s=="sqrt" or n.s=="float"): fl_=1
  if n.k=="idx": if n.a[0].s in GA: if GA[n.a[0].s].f: fl_=1
 fl_ and not (lp and dv)
kc(k,x)=Kc(k,x,"",x.a[:0],x,nil,nil,x,x.a[:0],ki 0,ki 0,0,0,0,0,x.a[:0],x,x.a[:0],0,0,[ki 0],"",0,0,0,0,0,ki 0,0,0,nil)
# run the body for W values of the innermost generator at once
klanes(key,gs,body,sk,cm,ov,olo,ohi)=
 j=lastg gs
 C=kc("inner",body)
 C.key=key
 C.g=gs[j]
 C.cds=gs[j+1:]
 C.sk=sk
 C.cm=cm
 C.ov=ov
 C.olo=olo
 C.ohi=ohi
 q=lget(key,ov?8:32,1)
 C.ia=q.a
 C.ib=q.b
 K=ov?1:max(1,min(8,26//(q.b+2)))
 K=1<<(bl K-1)
 W=oVB*8//q.a*K
 tc=ov?kar("-",ohi,olo,8,""):dtrip gs[j]
 if not ov: while W>64: W=W//2
 if tc.cc: while W>max(cint tc,1): W=W//2
 C.W=W
 if not len C.cds: kshape(body,C)
 if ov: krun C
 else: kloops(gs[:j],C,cm,"")
 W
# pre-statements, exactly one while loop, post-expression: lanes can be handed the next item
kshape(b,C)=
 if b.k!="block": return
 l=b.a[0].a
 ws=[i,st in l,st.k=="while": i]
 if len ws!=1: return
 w=ws[0]
 for i,st in l: if i!=w: if dyn st: return
 if dyn l[w].a[1]: return
 if dyn l[w].a[0]: return
 C.pre=l[:w]
 C.wh=l[w]
 C.post=l[w+1:]
 C.ref=1
klinner(C)=
 global xW,xLW,xMW,xVS,xMK,xWM,xPD,xBI,xNF
 g=C.g
 lo,hi,st=kext g
 if hi.k=="0": hi=ki 1
 z0=ceq(lo,0) or not C.cm
 if C.ov:
  lo=C.olo
  hi=C.ohi
 W=C.W
 xW=W
 xLW=oVB==64?C.ia:min(C.ia,32)
 xMW=C.ov?8:32
 xVS={"":1}
 xMK=""
 xWM=0
 xPD=0
 sv=copy xBI
 if C.ref and oVB>=32: krecyc(C,lo,hi)
 else:
  wide=0
  if C.cm and lo.cc and hi.cc: wide=cint hi-cint lo>=W
  f=Fi(0,"","","","","",lo,0)
  if W>=2: f=fib(lo,hi,ki W)
  if f.ok:
   i=f.i
   if wide: i=kmm(0,i,ki(cint hi-W))
   x=q0("i","",0,1,lo.lo,max(lo.lo,sadd(hi.hi,-1)))
   x.st=1
   x.base=i
   xBI[g.s]=x
   fit=wide
   if lo.cc and hi.cc: fit=wide or (cint hi-cint lo)%W==0
   if not fit: xMK=ktob(kcm("<",q0("i",ks(x,64),64,1,lo.lo,IMAX),hi),1)
   D=kc("cds",C.body)
   D.sk=C.sk
   D.olo=x
   D.ohi=lo
   D.ov=z0
   kloops(C.cds,D,0,"")
   xMK=""
   fie(f,"")
 a=xMW
 b=len xVS-1
 xW=0
 xMK=""
 xVS={"":1}
 xBI=sv
 xWM=0
 xNF={"":1}
 o=lget(C.key,C.ov?8:32,1)
 knote(C.key,max(o.a,a),max(o.b,b))
xbindx(u,W,iw,p,lo,hi)=
 xBI[u]=q0("i",op("load <{W} x i{iw}>, ptr {p}"),iw,1,lo,hi)
 seen wd(lo,hi)
krecst(C,m,u,W,iw,p,lo,hi)=
 global xMK,xWM
 xbindx(u,W,iw,p,lo,hi)
 xMK=m
 xWM=0
 for st in C.pre: kstm st
 xMK=""
# every lane that finishes its item immediately receives the next one
krecyc(C,lo,hi)=
 global xMK,xWM,xNF,xCU,xVS
 W=xW
 T="<{W} x i1>"
 u=C.g.s
 iw=xLW<=32 and sadd(hi.hi,2*W)<1<<31 and lo.lo>-(1<<31)?32:64
 J="<{W} x i{iw}>"
 xp=xs("%lv."+u,J)
 act=xs("%act."+u,T)
 val_=xs("%val."+u,T)
 nx=xs("%nx."+u,"i64")
 l=ks(lo,64)
 H=ks(hi,64)
 Hx=ks(hi,iw)
 full=ktrue()
 rl=lo.lo
 rh=max(lo.lo,sadd(hi.hi,-1))
 names={"":1}
 for n in walk L C.post: if n.k=="var": names[n.s]=1
 asg=kasg(C.pre+[C.wh],{"":1})
 base=without(xCU,asg)
 em("store {J} {op("add {J} {splat("i{iw}",ks(lo,iw))}, {iota(iw,1)}")}, ptr {xp}")
 v0=op("icmp slt {J} {op("load {J}, ptr {xp}")}, {splat("i{iw}",Hx)}")
 em "store {T} {v0}, ptr {val_}"
 em("store i64 {op("add i64 {l}, {W}")}, ptr {nx}")
 xVS={"":1}
 krecst(C,v0,u,W,iw,xp,rl,rh)
 em "store {T} {v0}, ptr {act}"
 head=lab()
 step_=lab()
 ret=lab()
 fill=lab()
 done=lab()
 jmp head
 lbl head
 xCU=copy base
 a0=op("load {T}, ptr {act}")
 xbindx(u,W,iw,xp,rl,rh)
 xMK=a0
 a=land(a0,ktob(kbo kx(C.wh.a[0],8),1))
 xMK=""
 bs=op("bitcast {T} {a} to i{W}")
 cnt=kca("i{W}","llvm.ctpop.i{W}",["i{W} {bs}"])
 left=op("icmp slt i64 {op("load i64, ptr {nx}")}, {H}")
 thr=op("select i1 {left}, i{W} {W-max(1,W//4)}, i{W} 0")
 br(op("icmp ugt i{W} {cnt}, {thr}"),step_,ret)
 # one step of the loop for all active lanes
 lbl step_
 xbindx(u,W,iw,xp,rl,rh)
 kfacts(C.wh.a[0],1)
 xMK=a
 xWM=1
 xNF={"":1}
 for k in asg: if not k in names: xNF[k]=1
 for st in C.wh.a[1].a: kstm st
 xNF={"":1}
 xWM=0
 for k in asg: del(xCU,k)
 xMK=""
 em "store {T} {a}, ptr {act}"
 jmp head
 # hand finished lanes to the consumer
 lbl ret
 xCU=copy base
 xbindx(u,W,iw,xp,rl,rh)
 vl=op("load {T}, ptr {val_}")
 d=op("and {T} {vl}, {op("xor {T} {a}, {full}")}")
 xMK=d
 t=C.post[len C.post-1]
 kstms(C.post[:-1],t)
 r=kx(t.a[0].a[0],8)
 x=xBI[u]
 ksink(C.sk,r,ceq(lo,0) or not C.cm?x:kar("-",x,lo,8,""),d)
 xMK=""
 br(left,fill,done)
 lbl fill
 free=op("xor {T} {a}, {full}")
 rk=kca(J,"llvm.masked.expandload.v{W}i{iw}",["ptr {ktab iw}","{T} {free}","{J} zeroinitializer"])
 n=op("load i64, ptr {nx}")
 nxv=op("add {J} {splat("i{iw}",iw==64?n:op("trunc i64 {n} to i32"))}, {rk}")
 em("store {J} {op("select {T} {free}, {J} {nxv}, {J} {x.r}")}, ptr {xp}")
 fc=kca("i{W}","llvm.ctpop.i{W}",["i{W} {op("bitcast {T} {free} to i{W}")}"])
 em("store i64 {op("add i64 {n}, {W==64?fc:op("zext i{W} {fc} to i64")}")}, ptr {nx}")
 inr=op("icmp slt {J} {nxv}, {splat("i{iw}",Hx)}")
 nv=op("and {T} {free}, {inr}")
 em("store {T} {op("or {T} {nv}, {a}")}, ptr {val_}")
 xCU=copy base
 krecst(C,nv,u,W,iw,xp,rl,rh)
 em("store {T} {op("or {T} {a}, {nv}")}, ptr {act}")
 jmp head
 lbl done
 xCU=copy base
ktab(w)=
 n="@iota.{xW}.{w}"
 if not n in xGN:
  xGN[n]=1
  xGL.push("{n} = private constant <{xW} x i{w}> {iota(w,1)}, align 64")
 n
# --- what happens inside a nest
krun(C)=
 if xBAD: return
 k=C.k
 if k=="red":
  v=kx(C.body,8)
  kupd(C,v,C.ar and C.g.s in xBI?xBI[C.g.s]:qz(),"")
 elif k=="comp":
  v=kx(C.body,8)
  if v.k!="0": kast1(klinv(C.dv,xCS),v)
 elif k=="inner": klinner C
 elif k=="cds":
  v=kx(C.body,8)
  ksink(C.sk,v,C.ov?C.olo:kar("-",C.olo,C.ohi,8,""),xMK)
 elif k=="probe":
  q=q0("i","%probe",64,0,0,C.n-1)
  q.ln=C.g.s
  xBI[C.g.s]=q
  kpart(C,q,ki 0)
 elif k=="ldir": _=klanes("N.{C.x.id}",[C.g],C.sk.body,C.sk,1,1,C.olo,C.ohi)
 elif k=="split": ksplit C
 else: ktile C
kpart(C,i,z)=
 xBI[C.g.s]=i
 if C.oi: xCS.push(z)
 krun C.nx
 if C.oi: _=pop xCS
# row major index with the extents dv
klinv(dv,ix)=
 r=ix[0]
 for d in 1..len ix: r=kar("+",kar("*",r,dv[d],64,""),ix[d],64,"")
 r
ksink(C,v,i,m)=
 global xMK
 if C.k=="red": kupd(C,v,i,m)
 else:
  xMK=m
  kast1(klinv(C.dv,xCS+[i]),v)
# --- reductions
kupd(C,v0,idx,m0)=
 v=v0
 k=C.x.s
 cn=k=="count" or k=="any" or k=="all"
 if cn: v=kbo v
 if v.k=="0": return
 kjoin("body.{C.x.id}",v)
 mask=m0
 if xW and mask=="": mask=xMK
 isv=xW>0
 if cn or k=="sum" or k=="prod":
  if mask!="" and xW: v=v.k=="b"?q0("b",land(mask,ktob(v,1)),1,1,0,1):ksel(q0("b",mask,1,1,0,1),v,C.idn)
  a=kget(C.key,isv)
  r=kar(k=="prod"?"*":"+",a.k=="0"?ki 0:a,v,8,FAST)
  if k!="prod" and v.k!="f":
   r.lo=min(0,smul(v.lo,C.n))
   r.hi=max(0,smul(v.hi,C.n))
  if k=="any" or k=="all":
   r.lo=0
   r.hi=C.n
  kjoin(C.key,r)
  kput(C.key,r,isv)
  return
 a=kget(C.key,isv)
 if C.ar:
  bk="best.{C.x.id}"
  hk="has.{C.x.id}"
  c=a.k!="0"?kcm(C.mx?">":"<",v,a):kb 1
  fst=kget(hk,isv)
  kjoin(hk,ki 1)
  if a.k!="0": c=kbo kar("|",c,kcm("==",fst,ki 0),8,"")
  if mask!="": c=q0("b",land(mask,ktob(c,1)),1,1,0,1)
  kjoin(bk,idx)
  kput(bk,ksel(c,idx,kget(bk,isv)),isv)
  kput(hk,kar("|",fst,c,8,""),isv)
  r=ksel(c,v,a)
 else:
  r=kmm(C.mx,a,v)
  if mask!="" and xW: r=ksel(q0("b",mask,1,1,0,1),r,a)
 q=q0(r.k,r.r,r.w,r.v,v.lo,v.hi)
 kjoin(C.key,q)
 kput(C.key,r,isv)
kident(C)=
 if C.idn.k!="0": return C.idn
 b="body.{C.x.id}"
 if not b in xVT: return ki 0
 t=xVT[b]
 t.f?kf(C.mx?-inf:inf):ki(C.mx?t.lo:t.hi)
kinit(C,vc)=
 kjoin(C.key,kident C)
 kput(C.key,kident C,vc)
 if C.ar:
  kput("best.{C.x.id}",ki 0,vc)
  kput("has.{C.x.id}",ki 0,vc)
kred(x)=
 global xW,xLW,xGR,xIN,xLA
 k=x.s
 gs=x.a[1].a
 body=x.a[2]
 if k=="all": body=nd("un","not",[nil,body],0)
 C=kc("red",x)
 C.key="acc.{x.id}"
 C.body=body
 C.ar=k.starts("arg")
 C.mx="max" in k
 rg=[g in gs,g.k!="if": g]
 if C.ar and len rg!=1: return kno()
 C.g=rg[0]
 if not C.ar and ksmall x:                                                 # small constant ranges: unroll with constant indices
  u=0
  if xW: u=not dyn body
  if not u: if len walk body<200 and (all g in gs: g.k=="rng"): u=flatk(gs,body)
  if u: return kunroll(k,gs,body)
 lanes=kuse(gs,body) and k!="any" and k!="all"
 C.idn=k=="prod"?ki 1:k=="sum" or k=="count" or k=="any" or k=="all"?ki 0:qz()
 if C.ar: kjoin("best.{x.id}",ki 0)
 n=1
 for g in rg:
  h=1<<62
  if g.k=="rng":
   t=dtrip g
   if t.k=="i": h=max(t.hi,0)
  n=min(smul(n,h),1<<62)
 C.n=max(1,n)
 if C.ar: kjoin("has.{x.id}",ki 0)
 if lanes:
  lk="L.{x.id}"
  wk="W.{x.id}"
  q=lget(lk,32,1)
  lw=oVB==64?q.a:min(q.a,32)
  xW=lget(wk,8,0).a
  xLW=lw
  kinit(C,1)
  xW=0
  W2=klanes(lk,gs,body,C,0,0,ki 0,ki 0)
  knote(wk,W2,0)
  xW=W2
  xLW=lw
  return khred(C,W2)
 isv=xW>0
 kinit(C,isv)
 og=xGR
 md=""
 if not xW and k!="any" and k!="all":
  a=newgr()
  md=", !llvm.loop !{a+2}"
  xGR=a
 si=xIN
 xIN=k=="sum"
 lv=xLA
 xLA=1
 if xW: kloops(gs,C,0,"")
 elif dyn body: kloops(gs,C,0,"")
 else: ksplits(gs,C,0,md,body,0)
 xLA=lv
 xGR=og
 xIN=si
 r=kget(C.ar?"best.{x.id}":C.key,isv)
 if k=="count" and r.k=="i": r.lo=0
 if k=="any": return kbo r
 if k=="all": return q0("b",op("xor {vty("i1",isv)} {ktob(kbo r,isv)}, {ktob(kb 1,isv)}"),1,isv,0,1)
 r
khfin(o,v,t,T)=kca(t,"llvm.vector.reduce.{o}.v{xW}{t=="double"?"f64":t}",["{T} {v}"])
khred(C,W)=
 global xW
 k=C.x.s
 r=kget(C.key,1)
 ty,w=ksty(C.key,1)
 T=vty(ty,1)
 lo=r.lo
 hi=r.hi
 db=ty=="double"
 if C.ar:
  h=kbo kget("has.{C.x.id}",1)
  t=xVT[C.key]
  q=ksel(h,r,db?kf(C.mx?-inf:inf):ki(C.mx?t.lo:t.hi))
  b=khfin((db?"f":"s")+(C.mx?"max":"min"),q.r,ty,T)
  c_=op(db?"fcmp oeq {T} {q.r}, {splat(ty,b)}":"icmp eq {T} {q.r}, {splat(ty,b)}")
  c=q0("b",op("and <{W} x i1> {c_}, {ktob(h,1)}"),1,1,0,1)
  ix=kget("best.{C.x.id}",1)
  it,iw=ksty("best.{C.x.id}",1)
  y=ksel(c,q0("i",ks(ix,iw),iw,1,ix.lo,ix.hi),ki ix.hi)
  t2_="i{y.w}"
  v=q0("i",khfin("smin",y.v?y.r:kast(y,y.w,1),t2_,"<{W} x {t2_}>"),y.w,0,ix.lo,ix.hi)
  xW=0
  return v
 if db:
  if k=="sum" or k=="prod":
   f="llvm.vector.reduce.{k=="sum"?"fadd":"fmul"}.v{W}f64"
   if not f in xDC: xDC[f]="declare double @{f}(double, {T})"
   u=op("call reassoc nsz contract double @{f}(double {hexfl(k=="sum"?0.:1.)}, {T} {r.r})")
  else: u=khfin("f"+k,r.r,"double",T)
  xW=0
  return q0("f",u,64,0,0,0)
 u=khfin(k=="sum" or k=="count"?"add":k=="prod"?"mul":k=="max"?"smax":"smin",r.r,ty,T)
 xW=0
 q0("i",u,w,0,k=="count"?0:lo,hi)
kunr(C,gs,cs)=
 k=C.x.s
 if len gs==0:
  v=kx(C.body,8)
  lg=k=="any" or k=="all"
  if k=="count" or lg: v=kbo v
  for c in cs: v=ksel(c,v,k=="sum" or k=="count" or lg?ki 0:k=="prod"?ki 1:qz())
  if v.k=="0": return
  if (k=="max" or k=="min") and len cs:
   _=kno()
   return
  a=C.ac
  C.ac=a.k=="0"?v:k=="sum" or k=="count"?kar("+",a,v,8,FAST):k=="prod"?kar("*",a,v,8,""):lg?kar("|",a,v,8,""):kmm(k=="max",a,v)
  return
 g=gs[0]
 if g.k=="if":
  c=kbo kx(g.a[0],8)
  if not c.cc: kunr(C,gs[1:],cs+[c])
  elif c.ci: kunr(C,gs[1:],cs)
  return
 lo,hi,st=kext g
 i=cint lo
 while i<cint hi and not xBAD:
  xBI[g.s]=ki i
  kunr(C,gs[1:],cs)
  i+=cint st
kunroll(k,gs,body)=
 global xBI
 C=kc("unroll",body)
 C.x=nd("",k,[],0)
 C.body=body
 C.ac=qz()
 sv=copy xBI
 kunr(C,gs,[ki 0][:0])
 xBI=sv
 r=C.ac
 if r.k=="0": r=ki(k=="prod")
 if k=="any": return kbo r
 if k!="all": return r
 b=kbo r
 b.cc?kb(not b.ci):q0("b",op("xor {vty("i1",b.v)} {b.r}, {ktob(kb 1,b.v)}"),1,b.v,0,1)
# peel the borders of the innermost loop when the body wraps indices with (x+c)%n
ksplits(gs,C,oi,md,ast,ln)=
 global xWR,xWL,xWH,xWN
 j=lastg gs
 g=gs[j]
 if g.k!="rng" or j!=len gs-1:
  kloops(gs,C,oi,md)
  return
 z=dsv()
 lo,hi,st=kext g
 drs z
 D=kc("ldir",C.x)
 D.g=g
 D.sk=C
 D.nx=C
 D.oi=oi
 D.md=md
 D.ln=ln
 if not (any n in walk ast: n.k=="bin" and n.s=="%"):
  if ln and ceq(lo,0) and hi.cc and ceq(st,1): if cint hi>=64:
   D.olo=lo
   D.ohi=hi
   kloops(gs[:j],D,oi,"")
   return
  kloops(gs,C,oi,md)
  return
 if not ceq(lo,0) or not hi.cc or not ceq(st,1):
  kloops(gs,C,oi,md)
  return
 n=cint hi
 o1=xWR
 o2=xWL
 o3=xWH
 o4=xWN
 xWR=g.s
 xWL=0
 xWH=0
 xWN=n
 D.n=n
 D.k="probe"
 z=dsv()
 kloops(gs[:j],D,oi,"")
 drs z
 D.L=xWL
 D.R=xWH
 xWR=o1
 xWL=o2
 xWH=o3
 xWN=o4
 s=D.L+D.R
 if s==0 or s>=n or s>64:
  kloops(gs,C,oi,md)
  return
 D.k="split"
 kloops(gs[:j],D,oi,"")
ksplit(D)=
 global xBI
 sv=copy xBI
 n=D.n
 l=ki D.L
 h=ki(n-D.R)
 if D.ln and n-D.L-D.R>=64: _=klanes("N.{D.x.id}",[D.g],D.sk.body,D.sk,1,1,l,h)
 else:
  f=fib(l,h,ki 1)
  if f.ok:
   kpart(D,f.i,f.i)
   fie(f,D.md)
 xBI=copy sv
 f=fib(ki 0,ki(D.L+D.R),ki 1)
 if f.ok:
  c=kcm("<",f.i,l)
  i=ksel(c,q0("i",f.i.r,64,0,0,n-1),kar("+",f.i,ki(n-D.L-D.R),64,""))
  kpart(D,i,i)
  fie(f,"")
 xBI=sv
# --- arrays of results
kcomp(x)=
 global xCS,xGR,xLA
 gs=x.a[0].a
 body=x.a[1]
 C=kc("comp",x)
 C.body=body
 dv=[g in gs: ktrip g]
 if (any d in dv: d.k=="0"): dv=[d in dv: d.k=="0"?ki 1:d]
 if len dv>1: for i,d in dv: if not d.cc:                                  # keep extents in slots: they are used inside the loops
  kk="ext.{x.id}.{i}"
  kjoin(kk,d)
  kput(kk,d,0)
  dv[i]=kget(kk,0)
 C.dv=dv
 xCS=[ki 0][:0]
 if ktileable(gs,body,dv):
  C.k="tile"
  C.gs=gs
  C.g=body.a[1].a[0]
  C.key="T.{x.id}"
  kjoin("tacc.{body.id}",ki 0)
  kloops(gs[:-2],C,1,"")
  return
 if kuse(gs,body):
  _=klanes("L.{x.id}",gs,body,C,1,0,ki 0,ki 0)
  return
 a=newgr()
 og=xGR
 xGR=a
 lv=xLA
 xLA=1
 nar=oVB>=16 and narrow1 body
 if nar: nar=not dyn body
 if nar: nar=narrow2 body
 ksplits(gs,C,1,dyn body?"":", !llvm.loop !{a+2}",body,nar)
 xGR=og
 xLA=lv
narrow1(b)=not GA["$out"].f and GA["$out"].w<=16
# only small integers are read
narrow2(b)=
 r=0
 for n in walk b: if n.k=="idx":
  r=1
  g=GA[n.a[0].s]
  if g.f or g.w>16: return 0
 r
zero1(g)=g.k=="rng" and isnum(g.a[1],0) and (g.a[3]==nil or isnum(g.a[3],1))
ktileable(gs,body,dv)=
 global xTI
 if len gs<2 or body.k!="red" or body.s!="sum": return 0
 if not kuse(gs,body): return 0
 p=gs[len gs-2:]
 bg=body.a[1].a
 if not zero1 p[0] or not zero1 p[1] or len bg!=1: return 0
 if bg[0].k!="rng": return 0
 for n in walk L bg: if n.k=="var" and (n.s==p[0].s or n.s==p[1].s): return 0
 if dyn body.a[2]: return 0
 if (any n in walk body.a[2]: n.k=="block"): return 0
 d0=dv[len dv-2]
 d1=dv[len dv-1]
 if d0.cc and d1.cc: if cint d0>=64 and cint d1>=64: return 1
 if not xMT: return 0
 if d0.cc: if cint d0<64: return 0
 if d1.cc: if cint d1<64: return 0
 xTI={"":1}                                                                # sizes known at run time only: kernel.mo checks them in front
 if not d0.cc: xTI[p[0].s]=1
 if not d1.cc: xTI[p[1].s]=1
 1
# rows x vectors of accumulators live in registers while the contraction index runs
ktile(C)=
 global xW,xLW,xMW,xVS,xMK,xPD,xBI,xIN
 body=C.body
 gi=C.gs[len C.gs-2]
 gj=C.gs[len C.gs-1]
 gk=C.g
 bk="tacc.{body.id}"
 info=lget(C.key,32,0)
 W=oVB*8//info.a*(oVB==64?4:2)
 R=6
 sv=copy xBI
 n=ktrip gi
 m=ktrip gj
 nR=kar("-",n,ki R,64,"")
 mW=kar("-",m,ki W,64,"")
 fj=fib(ki 0,m,ki W)
 if fj.ok:
  fi=fib(ki 0,n,ki R)
  if fi.ok:
   j=kmm(0,fj.i,mW)
   i=kmm(0,fi.i,nR)
   xW=W
   xLW=info.a
   xMW=32
   xVS={"":1}
   xMK=""
   xPD=0
   js=q0("i","",0,1,0,max(sadd(m.hi,-1),0))
   js.st=1
   js.base=j
   ii=[r<R: kar("+",i,ki r,64,"")]
   ty,w=ksty(bk,1)
   T=vty(ty,1)
   ps=[r<R: xs("%ta{r}.{body.id}",T)]
   for q in ps: em "store {T} zeroinitializer, ptr {q}"
   xBI[gj.s]=js
   lo,hi,st=kext gk
   tn=max(1,(dtrip gk).hi)
   xIN=1
   f=fib(lo,hi,st)
   if f.ok:
    xBI[gk.s]=f.i
    for r<R:
     xBI[gi.s]=ii[r]
     v=kx(body.a[2],8)
     if v.k=="0": continue
     z=kar("+",ktacc(ps[r],T,ty,w,bk),v,8,FAST)
     if v.k!="f":
      z.lo=min(0,smul(v.lo,tn))
      z.hi=max(0,smul(v.hi,tn))
     kjoin(bk,z)
     em("store {T} {ty=="double"?ktof(z,1):kast(z,w,1)}, ptr {ps[r]}")
    fie(f,"")
   xIN=0
   for r<R:
    v=ktacc(ps[r],T,ty,w,bk)
    kast1(klinv(C.dv,xCS+[ii[r],js]),v)
   mw=xMW
   xW=0
   xVS={"":1}
   knote(C.key,max(mw,info.a),0)
   fie(fi,"")
  fie(fj,"")
 xBI=sv
ktacc(p,T,ty,w,bk)=
 o=op("load {T}, ptr {p}")
 ty=="double"?q0("f",o,64,1,0,0):q0("i",o,w,1,xVT[bk].lo,xVT[bk].hi)
# --- two-dimensional recurrences of which only the last cell is needed
hasl(x)=any n in walk x: n.k=="idx" and n.a[0].s=="$last"
# bound |x| when |cells| <= B: returns kind, c, base.  1: |x| <= base, 2: |x| <= max(B+c, base), 0: unknown
growth(x)=
 if not hasl x:
  v=kx(x,8)
  if not isi v: return 0,0,0
  return 1,0,max(sabs v.lo,sabs v.hi)
 if x.k=="idx": return 2,0,0
 if x.k=="bin" and (x.s=="+" or x.s=="-"):
  a,b,c=growth x.a[1]
  d,e,f=growth x.a[2]
  if a==0 or d==0 or a==2 and d==2: return 0,0,0
  if a==1: return 2,sadd(e,c),f?sadd(f,c):0
  return 2,sadd(b,f),c?sadd(c,f):0
 l=x.a[:0]
 if x.k=="nary":
  if x.s!="min" and x.s!="max": return 0,0,0
  l=x.a[1].a
 elif x.k=="cond":
  if hasl x.a[0]: return 0,0,0                                             # decided by the cells themselves
  c_=kbo kx(x.a[0],8)
  if c_.cc: return growth(c_.ci?x.a[1]:x.a[2])
  l=x.a[1:3]
 else: return 0,0,0
 k=1
 g=0
 h=0
 bad_=0
 for q in l:
  a,b,c=growth q
  if a==0: bad_=1
  if a==2:
   g=k==2?max(g,b):b
   k=2
  h=max(h,c)
 bad_?0:k,g,h
wat(i,j)=
 xBI[xRG[0].s]=i
 xBI[xRG[1].s]=j
wix(lo,hi)=q0("i","%q",64,0,lo,max(lo,hi))
wgr(b,i,j)=
 z=dsv()
 wat(i,j)
 a,c,d=growth b
 drs z
 a,c,d
# bound of all cells for rows+columns <= cap: border values plus growth per step, or -1
wbound(b,cap,hiI,hiJ)=
 I1=min(hiI,cap)
 J1=min(hiJ,cap)
 a,b0,c=wgr(b,ki 0,wix(0,J1))
 d,e0,f=wgr(b,wix(0,I1),ki 0)
 g,h,i=wgr(b,wix(1,I1),wix(1,J1))
 if a!=1 or d!=1 or g==0: return -1
 sadd(smul(h,cap+2),max(c,f,i))
wlimit(b,cap,hiI,hiJ)=
 lo=0
 hi=cap
 while lo<hi:
  mid=(lo+hi+1)//2
  q=wbound(b,mid,hiI,hiJ)
  if q>=0 and q<cap: lo=mid
  else: hi=mid-1
 lo
wtry(b,i,j,mode)=
 global xRC
 z=dsv()
 wat(i,j)
 xRC=mode
 v=kx(b,8)
 xRC=0
 drs z
 v
wlow(b,i,j)=
 v=wtry(b,i,j,2)
 isi v and v.lo>=0
krec(x)=
 global xRG
 gs=x.a[0].a
 body=x.a[1]
 xRG=gs
 dv=[g in gs: ktrip g]
 for n in walk body: if n.k=="idx" and n.a[0].s=="$last":
  o=offs n.a[1].a
  if o<1 or o>3: return kno()
 u=q0("i","%q",64,0,1,1<<20)
 fl_=wtry(body,u,u,1).k=="f"
 if not fl_: fl_=wtry(body,ki 0,u,1).k=="f"
 if not fl_: fl_=wtry(body,u,ki 0,1).k=="f"
 lane=not fl_ and oVB>=16
 if lane: lane=not dyn body
 if not lane: kjoin("cell.{body.id}",ki 0)
 for i,d in dv:
  kk="wv.{body.id}.{i}"
  kjoin(kk,d)
  kput(kk,d,0)
  if not d.cc: dv[i]=kget(kk,0)
  dv[i].hi=min(dv[i].hi,1<<31)
 if lane: wavef(body,dv[0],dv[1])
 else: rolling(body,dv[0],dv[1])
 r=op("load {xWF?"double":"i64"}, ptr %last.$last")
 xWF?q0("f",r,64,0,0,0):q0("i",r,64,0,IMIN,IMAX)
# without SIMD: one row instead of the whole table, border tests peeled off
rat(row,j)=op("getelementptr {xTY}, ptr {row}, i64 {ks(j,64)}")
rcell(body,row,i,j,ab)=
 global xRC,xUP
 wat(i,j)
 q=rat(row,j)
 xUP=ab?op("load {xTY}, ptr {q}, align {xRW//8}"):""
 up=xUP
 xRC=3
 v=kx(body,8)
 xRC=0
 kjoin(xWV,v)
 al="align {xRW//8}"
 r=xTY=="double"?ktof(v,v.v):ks(v,xRW)
 em "store {xTY} {r}, ptr {q}, {al}"
 em "store {xTY} {r}, ptr {xLF}, {al}"
 if ab: em "store {xTY} {up}, ptr {xDG}, {al}"
rline(body,row,i,m,hiJ,ab)=
 rcell(body,row,i,ki 0,ab)
 if m.hi>1:
  f=fib(ki 1,m,ki 1)
  if f.ok:
   rcell(body,row,i,q0("i",f.i.r,64,0,1,max(1,hiJ)),ab)
   fie(f,"")
rolling(body,n,m)=
 global xTY,xRW,xWV,xLF,xDG,xWF,xBI
 xWV="cell.{body.id}"
 sb=copy xBI
 xTY,xRW=ksty(xWV,0)
 res=xs("%last.$last","i64")
 row=kca("ptr","rt_alloc",["i64 {op("mul i64 {ks(m,64)}, {xRW//8}")}"])
 xDG=xs("%dg.$last",xTY)
 xLF=xs("%lf.$last",xTY)
 hiJ=max(sadd(m.hi,-1),0)
 rline(body,row,ki 0,m,hiJ,0)
 f=fib(ki 1,n,ki 1)
 if f.ok:
  rline(body,row,q0("i",f.i.r,64,0,1,max(1,sadd(n.hi,-1))),m,hiJ,1)
  fie(f,"")
 xBI=sb
 r=op("load {xTY}, ptr {rat(row,kar("-",m,ki 1,64,""))}, align {xRW//8}")
 if xTY=="double":
  em "store double {r}, ptr {res}"
  xWF=1
 else: em("store i64 {ks(q0("i",r,xRW,0,xVT[xWV].lo,xVT[xWV].hi),64)}, ptr {res}")
# sweep anti-diagonals with SIMD, keep three of them, choose 16 or 32 bit cells from a growth bound
wavef(body,n,m)=
 sm=kar("+",n,m,64,"")
 hiI=max(sadd(n.hi,-1),0)
 hiJ=max(sadd(m.hi,-1),0)
 a,b,c=wgr(body,wix(1,hiI),wix(1,hiJ))
 # cells only shifted and compared with each other, never negative: store them offset by 32000 to use all 16 bits
 sh=a==2 and c==0
 if sh: sh=wlow(body,wix(1,hiI),wix(1,hiJ))
 if sh: sh=wlow(body,ki 0,wix(0,hiJ))
 if sh: sh=wlow(body,wix(0,hiI),ki 0)
 en=lab()
 res=xs("%last.$last","i64")
 ls=[wlimit(body,sh?64000:32000,hiI,hiJ),wlimit(body,(1<<31)-(1<<20),hiI,hiJ),-1]
 for t<3:
  l=ls[t]
  if l>=0 and l<8: continue
  c_=l>=0?kcm("<=",sm,ki l):kb 1
  if c_.cc and not c_.ci: continue
  y=lab()
  z=lab()
  br(ktob(c_,c_.v),y,z)
  lbl y
  wave(body,16<<t,n,m,res,l<0?hiI:min(hiI,l),l<0?hiJ:min(hiJ,l),t==0 and sh?32000:0)
  jmp en
  lbl z
  if c_.cc: break
 jmp en
 lbl en
wnew(k,w)=kca("ptr","rt_alloc",["i64 {op("mul i64 {ks(k,64)}, {w//8}")}"])
wel(p,i)=op("getelementptr {xTY}, ptr {p}, i64 {ks(i,64)}")
wborder(body,i,j,bias,w)=
 wat(i,j)
 v=kx(body,8)
 if bias: v=kar("-",v,ki bias,8,"")
 ks(v,w)
wave(body,w,n,m,res,hiI,hiJ,bias)=
 global xTY,xRW,xW,xLW,xMW,xVS,xMK,xPD,xRC,xRR,xP1,xP2,xBI
 W=oVB*8//w
 xTY="i{w}"
 xRW=w
 ty=xTY
 one=ki 1
 H=ki 2048
 al="align {w//8}"
 sb=copy xBI
 N1=q0("i",op("add i64 {ks(n,64)}, -1"),64,0,0,hiI)
 M=q0("i",ks(m,64),64,0,1,hiJ+1)
 row=wnew(M,w)
 bufs=[j<3: xs("%d{j}.{w}.$last","ptr")]
 for b in bufs: em("store ptr {wnew(kar("+",H,one,8,""),w)}, ptr {b}")
 f=fib(ki 0,M,one)
 if f.ok:
  em("store {ty} {wborder(body,ki 0,q0("i",f.i.r,64,0,0,hiJ),bias,w)}, ptr {wel(row,f.i)}, {al}")
  fie(f,"")
 fq=fib(ki 0,N1,H)
 if fq.ok:                                                                 # rows q+1 .. q+h; the row above comes from and goes back to row[]
  q=fq.i
  h=kmm(0,H,kar("-",N1,q,64,""))
  h=q0("i",ks(h,64),64,0,1,2048)
  ft=fib(ki 0,kar("+",h,M,64,""),one)
  if ft.ok:
   t=ft.i
   p=[b in bufs: op("load ptr, ptr {b}")]                                  # this, previous, before previous diagonal
   x=lab()
   y=lab()
   br(op("icmp slt i64 {t.r}, {M.r}"),x,y)
   lbl x
   em("store {ty} {op("load {ty}, ptr {wel(row,t)}, {al}")}, ptr {p[0]}, {al}")
   jmp y
   lbl y
   l=kmm(1,kar("+",kar("-",t,M,64,""),one,64,""),one)
   l=q0("i",ks(l,64),64,0,1,2048)
   e=kmm(0,kar("+",h,one,64,""),t)
   e=q0("i",ks(e,64),64,0,0,2049)
   md=nounr()
   fr_=fib(l,e,ki W)
   if fr_.ok:
    r=fr_.i
    xW=W
    xLW=w
    xMW=w
    xVS={"":1}
    xMK=""
    xPD=1
    vi_=q0("i","",0,1,1,max(1,hiI))
    vi_.st=1
    vi_.base=kar("+",q,r,64,"")
    vj_=q0("i","",0,1,1,max(1,hiJ))
    vj_.st=-1
    vj_.base=kar("-",t,r,64,"")
    wat(vi_,vj_)
    xP1=p[1]
    xP2=p[2]
    xRR=r
    xRC=4
    v=kx(body,8)
    xRC=0
    em("store <{W} x {ty}> {kast(v,w,1)}, ptr {wel(p[0],r)}, {al}")
    xW=0
    xPD=0
    fie(fr_,md)
   x=lab()
   y=lab()
   br(op("and i1 {op("icmp sgt i64 {t.r}, 0")}, {op("icmp sle i64 {t.r}, {h.r}")}"),x,y)
   lbl x
   em("store {ty} {wborder(body,q0("i",op("add i64 {q.r}, {t.r}"),64,0,0,hiI),ki 0,bias,w)}, ptr {wel(p[0],t)}, {al}")
   jmp y
   lbl y
   x=lab()
   y=lab()
   br(op("icmp sge i64 {t.r}, {h.r}"),x,y)
   lbl x
   em("store {ty} {op("load {ty}, ptr {wel(p[0],h)}, {al}")}, ptr {wel(row,kar("-",t,h,64,""))}, {al}")
   jmp y
   lbl y
   em "store ptr {p[2]}, ptr {bufs[0]}"
   em "store ptr {p[0]}, ptr {bufs[1]}"
   em "store ptr {p[1]}, ptr {bufs[2]}"
   fie(ft,"")
  fie(fq,"")
 xBI=sb
 r_=op("load {ty}, ptr {wel(row,kar("-",M,one,64,""))}, {al}")
 em("store i64 {op("add i64 {op(w<64?"sext {ty} {r_} to i64":"add i64 {r_}, 0")}, {bias}")}, ptr {res}")
# --- statements
kstms(b,tail)=
 global xNF
 for i,st in b:
  nf=xNF
  if st.k=="while" and xW and not xLA:                                     # variables not read after a loop need no freezing
   rest={"":1}
   for n in walk L(b[i+1:]+[tail]): if n.k=="var": rest[n.s]=1
   xNF=copy nf
   for k in kasg([st],{"":1}): if not k in rest: xNF[k]=1
  kstm st
  xNF=nf
kblk(b)=kstms(b.a,nil)
kstm(st)=
 global xMK,xWM,xLA,xCU
 if xBAD: return
 k=st.k
 if k=="set":
  vs_=[e in st.a[1].a: kx(e,8)]
  for i,n in st.a[0].a: if vs_[i].k!="0": kstore(n.s,vs_[i])
  return
 if k=="expr":
  for e in st.a[0].a: _=kx(e,8)
  return
 asg=kasg([st],{"":1})
 lv=xLA
 c0=st.a[0]
 if k=="if":
  c=kbo kx(c0,8)
  base=copy xCU
  if c.cc:
   kblk(c.ci?st.a[1]:st.a[2])
   if c.ci:
    z=dsv()
    kblk st.a[2]
    drs z
   return
  if xW:
   m=xMK
   q=ktob(c,1)
   kfacts(c0,1)
   xMK=land(m,q)
   wm=xWM
   xWM=1
   xLA=1
   kblk st.a[1]
   xCU=without(base,asg)
   if len st.a[2].a:
    kfacts(c0,0)
    xMK=land(m,knot q)
    kblk st.a[2]
   xMK=m
   xWM=wm
   xLA=lv
  else:
   A=lab()
   B=lab()
   E=lab()
   br(c.r,A,B)
   lbl A
   kfacts(c0,1)
   kblk st.a[1]
   jmp E
   lbl B
   xCU=copy base
   kfacts(c0,0)
   kblk st.a[2]
   jmp E
   lbl E
  xCU=without(base,asg)
  return
 bs=without(xCU,asg)
 xCU=copy bs
 h=lab()
 b=lab()
 e=lab()
 if xW:
  m0=xMK
  wm=xWM
  T="<{xW} x i1>"
  p=xs("%wm{TN}",T)
  em("store {T} {land(m0,ktob(kbo kx(c0,8),1))}, ptr {p}")
  jmp h
  lbl h
  a=op("load {T}, ptr {p}")
  br(kca("i1","llvm.vector.reduce.or.v{xW}i1",["{T} {a}"]),b,e)
  lbl b
  xMK=a
  xWM=1
  xLA=1
  kfacts(c0,1)
  kblk st.a[1]
  xCU=copy bs
  em("store {T} {land(a,ktob(kbo kx(c0,8),1))}, ptr {p}")
  jmp h
  lbl e
  xMK=m0
  xWM=wm
  xLA=lv
  xCU=copy bs
  return
 jmp h
 lbl h
 c=kbo kx(c0,8)
 br(ktob(c,c.v),b,e)
 lbl b
 kfacts(c0,1)
 xLA=1
 kblk st.a[1]
 jmp h
 lbl e
 xLA=lv
 xCU=copy bs
 kfacts(c0,0)
