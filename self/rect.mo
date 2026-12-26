# a list of number lists that is only ever used through a[i][j] and always built rectangular becomes one flat matrix
use infer
allinsts()=
 out=[MAIN][:0]
 seen={}
 todo=[MAIN]
 while len todo:
  i=pop todo
  if i.name in seen: continue
  seen[i.name]=1
  out.push(i)
  for c in i.cl: todo.push(i.calls[c])
 out
cand(c)=
 if c.k!="L": return 0
 q=F c.a[0]
 if q.k!="L": return 0
 q=F q.a[0]
 q.k in NUMS and q.fix==""
vCELLS={0:1}
vROWS={0:{0:1}}
vBAD={0:1}
vUSE={0:{0:1}}
vGP={0:""}
vBUILD={0:1}
vI=MAIN
vgood={0:1}
note(c)=
 c=F c
 if cand c:
  vCELLS[c.id]=1
  r=F(c.a[0]).id
  if not r in vROWS: vROWS[r]={}
  vROWS[r][c.id]=1
constlen(x)=x.k=="comp" and len x.a[0].a==1 and x.a[0].a[0].k=="rng" and x.a[0].a[0].a[3]==nil
# can x build one row whose length does not depend on the outer loop variable v?  1 comprehension 2 repeated element 3 literal
rowof(x,v)=
 if constlen x and not usesvar(x.a[0].a[0].a[1],v) and not usesvar(x.a[0].a[0].a[2],v): return 1
 if x.k=="bin" and x.s=="*" and x.a[1].k=="lit" and len x.a[1].a[0].a==1 and not usesvar(x.a[2],v): return 2
 x.k=="lit" and len x.a[0].a>0?3:0
cellid(x)=x.id in vI.ty?F(vI.ty[x.id]).id:-1
reject(o)=
 for k in o: vBAD[k]=1
NOFLAT=set "bin typed slice redarr red"
NOPAR=set "bin slice redarr each un"
visit(x,par,pos)=
 if x==nil or x.k=="$": return 0
 if x.k=="[":
  for y in x.a: _=visit(y,par,pos)
  return 0
 c=cellid x
 if c>=0 and c in vCELLS:
  if not x.id in vUSE: vUSE[x.id]={}
  vUSE[x.id][c]=1
  ok=1
  if x.k=="lit":
   l=x.a[0].a
   if len l==0 or l[0].k!="lit": ok=0
   else:
    n=len l[0].a[0].a
    if n==0: ok=0
    for y in l: if y.k!="lit" or len y.a[0].a!=n: ok=0
  elif x.k=="comp": ok=constlen x and (rowof(x.a[1],x.a[0].a[0].s) in [1,2])
  elif x.k in NOFLAT or x.k=="call" and not x.id in vI.calls and not x.s in FIELDS: ok=0
  if ok and par!=nil:
   k=par.k
   if k=="idx" and pos==0: ok=len par.a[1].a==2 or vGP[par.id]!=""
   elif k=="call": ok=par.s=="len" or par.id in vI.calls or par.s in FIELDS
   elif k=="dim": ok=par.i==0
   elif k in NOPAR or k=="aug" and pos==0: ok=0
  if not ok: vBAD[c]=1
 elif c>=0 and c in vROWS:
  o=vROWS[c]
  ok=0
  if x.k=="idx" and len x.a[1].a==1 and cellid x.a[0] in o: ok=vGP[x.id]!=""
  elif par!=nil and (par.k=="lit" or par.k=="comp") and cellid par in o: ok=1
  if x.k=="lit" and par!=nil and par.k=="bin" and par.s=="*" and par.id in vBUILD: ok=1
  if not ok: reject o
 if x.k=="comp" and c>=0 and c in vCELLS: vBUILD[x.a[1].id]=1
 for j,y in x.a: _=visit(y,x,j)
 0
isg(x)=
 if not x.id in vUSE: return 0
 for k in vUSE[x.id]: if not k in vgood: return 0
 1
row1(x)=x.k=="idx" and len x.a[1].a==1 and isg x.a[0]
refit(x)=
 global UID
 if x==nil or x.k=="$": return 0
 if x.k=="[":
  for y in x.a: _=refit y
  return 0
 if x.k=="idx" and len x.a[1].a==1 and row1 x.a[0]: x.a=[x.a[0].a[0],L(x.a[0].a[1].a+x.a[1].a)]
 elif x.k=="call" and x.s=="len" and row1 x.a[1].a[0]:
  turn(x,"dim","",[x.a[1].a[0].a[0]])
  x.i=1
 elif x.k=="dim" and row1 x.a[0]:
  x.a=[x.a[0].a[0]]
  x.i=1
 elif x.k=="lit" and isg x: x.k="mlit"
 elif x.k=="comp" and isg x and len x.a[0].a==1:
  b=x.a[1]
  if b.k=="comp": x.a=[L(x.a[0].a+b.a[0].a),b.a[1]]
  else:
   UID+=1
   x.a=[L(x.a[0].a+[rng("j.{UID}",num(0,x.ln),b.a[2],nil,0,x.ln)]),b.a[1].a[0].a[0]]
 for y in x.a: _=refit y
 0
flatten()=
 global vCELLS,vROWS,vBAD,vUSE,vGP,vBUILD,vI,vgood
 vCELLS={}
 vROWS={}
 vBAD={}
 vUSE={}
 is_=allinsts()
 for i in is_:
  for k,c in i.ty: note c
  for k,c in i.pst: note c
  for k,c in i.site: note c
  for k,c in i.vars: note c
  for c in i.ps: note c
  note i.ret
 if len vCELLS==0: return 0
 for r,o in vROWS: if len o>1: reject o
 for i in is_:
  vI=i
  vGP={}
  vBUILD={}
  b=L i.f.body
  for x in walk b:
   if x.k=="idx" and len x.a[1].a==1: vGP[x.a[0].id]="idx"
   if x.k=="call" and x.s=="len" and not x.id in i.calls: vGP[x.a[1].a[0].id]="len"
   if x.k=="dim" and x.i==0: vGP[x.a[0].id]="len"
  _=visit(b,nil,0)
 ch=1
 while ch:
  ch=0
  for x,cs in vUSE:
   n=0
   for k in cs: n+=k in vBAD
   if n and n<len cs:
    reject cs
    ch=1
 vgood={}
 for k in vCELLS: if not k in vBAD: vgood[k]=1
 if len vgood==0: return 0
 seen={}
 for i in is_: if not i.f.id in seen:
  seen[i.f.id]=1
  _=refit L i.f.body
 1
