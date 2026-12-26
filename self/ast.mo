# syntax tree.  Every node has the same shape: k kind, s name or text, i and f number, a children.  A list of nodes is a node of kind "[", a piece of text one of kind "$".
# Children keep fixed places, unused ones are nil:
#  num s "f" for a float, i f   str s   nil   var s   bin s op [_ l r]   un s op [_ x]   cond [c x y]   tup lit mlit [L]   map [L of pairs]   fmt [L of $ or [x $]]
#  call s name [_ L]   idx [x L]   fld s [x]   slice [x lo hi]   typed s [_ n]   comp [L gens, x]   red s [_ L gens, x]   redarr s [_ x]   nary s [_ L]   block [L x]   dim i [x]
#  set [L targets, L values]   aug s op [t _ v]   expr [L]   if [c L L]   while [c L]   for [L gens, L]   return [x]   break   continue
#  generators: rng s name [_ lo hi step] i 1 = end included   each [L of $ names, x]   inf s name   if [c]
struct N k s i f a ln id rec
nid=0
nd(k,s,a,ln)=
 global nid
 nid+=1
 N(k,s,0,0.0,a,ln,nid,"")
L(a)=nd("[","",a,0)
S(s)=nd("$",s,[],0)
num(i,ln)=
 n=nd("num","",[],ln)
 n.i=i
 n.f=float i
 n
flt(f,ln)=
 n=nd("num","f",[],ln)
 n.f=f
 n
var(s,ln)=nd("var",s,[],ln)
rng(s,lo,hi,st,inc,ln)=
 n=nd("rng",s,[nil,lo,hi,st],ln)
 n.i=inc
 n
bin(o,l,r,ln)=nd("bin",o,[nil,l,r],ln)
callN(f,a,ln)=nd("call",f,[nil,L a],ln)
# e becomes another node in place, its identity stays
turn(e,k,s,a)=
 e.k=k
 e.s=s
 e.a=a
walk0(x,r)=
 if x==nil: return 0
 if x.k!="[" and x.k!="$": r.push(x)
 for y in x.a: _=walk0(y,r)
 0
# all nodes of a fragment, parents first
walk(x)=
 r=[nd("","",[],0)]
 r=r[:0]
 _=walk0(x,r)
 r
usesvar(x,v)=
 if x==nil: return 0
 if x.k=="var" and x.s==v: return 1
 for y in x.a: if usesvar(y,v): return 1
 0
fail(m)=
 warn("mote: {m}\n")
 exit 1
hexs="0123456789abcdef"
# text as Python would show it in an error message
quoted(s)=
 q=("'" in s) and not ("\"" in s)?"\"":"'"
 r=q
 for c in s: r+=c=='\n'?"\\n":c=='\t'?"\\t":c=='\r'?"\\r":c=='\\'?"\\\\":c<32 or c==127?"\\x{c:02x}":chr c==q?"\\"+q:chr c
 r+q
last(a)=a[len a-1]
