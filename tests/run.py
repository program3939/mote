"""Every program is compiled in several configurations; all must print the expected text (or fail with the expected error)."""
import sys, os, subprocess, importlib.machinery, importlib.util, shutil, tempfile, random
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R)
l = importlib.machinery.SourceFileLoader('mote', R+'/mote'); sp = importlib.util.spec_from_loader('mote', l); M = importlib.util.module_from_spec(sp); l.exec_module(M)
if 'MOTE' in os.environ:                                                    # test a compiled compiler instead: MOTE=path/of/mote.exe
    def build(src, out, cpu='native', small=False, stress=None, path='.'):
        d = tempfile.mkdtemp(); f = d+'/p.mo'; open(f, 'w', encoding='utf-8', newline='\n').write(src); n = (1, 0) if stress is True else stress
        r = subprocess.run([os.environ['MOTE'], 'build', f, '-o', out, '--cpu', cpu]+['--small']*small+(['--rt', f'-DNUR={n[0]}ULL'+(f' -DMLIM={n[1]}ULL' if n[1] else '')] if stress else []), capture_output=True, encoding='utf-8', errors='replace')
        shutil.rmtree(d, True)
        if r.returncode: raise M.Err(r.stderr.removeprefix('mote: ').rstrip('\n'))
        return out+'.exe'*(os.name == 'nt' and not out.endswith('.exe'))
    M.build = build
T = []
def t(src, want, inp='', args=()): T.append((src.strip('\n')+'\n', want, inp, args))
# --- numbers
t('-7//2,-7%2,7%-2,7//-2,-8//4,(-9)%4', '-4 1 -1 -4 -2 3'); t('x=-7\ny=2\nz=-2\nx//y,x%y,-x%z,-x//z', '-4 1 -1 -4'); t('1.5*2,2**-1,2**.5,10/4,1e3', '3 0.5 1.4142135623730951 2.5 1000')
t('0.1+0.2,1/3,1e21,1e300,5e-324,1.7976931348623157e308,123456789.125,1e-7,100.0', '0.30000000000000004 0.3333333333333333 1000000000000000000000 1'+'0'*300+' 0.'+'0'*323+'5 17976931348623157'+'0'*292+' 123456789.125 0.0000001 100')
t('"{3.14159:.2} {2.5:.0} {1.005:.2} {-0.5:.1} {1e15:.3} {0.125:.2} {12345.678:12.1}|{7:4}|{7:04}|{-7:05}|{255:x} {255:X} {5:b}|{"ab":5}|{"ab":>5}|"', '3.14 2 1.00 -0.5 1000000000000000.000 0.12      12345.7|   7|0007|-0007|ff FF 101|ab   |   ab|')
t('ones 255,abs(-4),int 3.9,sqrt 16,floor(-2.5),ceil(2.1),int(-2.5)', '8 4 3 4 -3 3 -2'); t('"{exp 1.0:.12} {log 10.0:.12} {sin 1.0:.12} {cos 1.0:.12} {atan2(1,2):.12} {pow(2,.5):.12} {3.7**2.5:.10}"', '2.718281828459 2.302585092994 0.841470984808 0.540302305868 0.463647609001 1.414213562373 26.3332407804')
t('int "42",int " -17 ",float "2.5e3",float ".5",int("x",7)', '42 -17 2500 0.5 7'); t('float "0.1",float "123456789012345678",float "1e-320",float "179769313486231570000e288",float "4.35"', '0.1 123456789012345680 0.'+'0'*319+'1 17976931348623157'+'0'*292+' 4.35')
t('x=1<<62\nx,x*2,1<<3|1,7&3^1,~5', '4611686018427387904 -9223372036854775808 9 2 -6'); t('min(3,4,-5),max(1,2.5),min("b","a")', '-5 2.5 a')
# --- control flow and functions
t('n=0\nfor i<10,i%2:n+=i\nn', '25'); t('for i in 1..10 by 3: i\nfor i in 3..=5: i*i\nfor i in 5..0 by -2: i', '1\n4\n7\n9\n16\n25\n5\n3\n1')
t('i=0\nwhile 1:\n i+=1\n if i%2: continue\n if i>8: break\n i\nelse_=3\nelse_', '2\n4\n6\n8\n3'); t('x=3\nif x>5: "a"\nelif x>2: "b"\nelse: "c"', 'b')
t('f(n)=n<2?n:f(n-1)+f(n-2)\nf(25)', '75025'); t('g(a,b)=b?g(b,a%b):a\ng(1071,462)', '21'); t('ev(n)=n==0?1:od(n-1)\nod(n)=n==0?0:ev(n-1)\nev(10),od(7),ev(7)', '1 1 0')
t('sq(x)=x*x\nsq(3),sq(1.5)\nmean(a)=sum(a)/len a\nmean([1,2]),mean([.5,1])', '9 2.25\n1.5 0.75'); t('dm(a,b)=a//b,a%b\nq,r=dm(17,5)\nq,r\ndm(9,2)', '3 2\n4 1')
t('f(x)=\n if x>5: return "big"\n y=x*2\n "small {y}"\nf(9)\nf(2)\nfor i<2: f(i)', 'big\nsmall 4\nsmall 0\nsmall 2'); t('c=0\ninc()=\n global c\n c+=2\ninc()\ninc()\nc', '4')
t('a,b=1,2\na,b=b,a\na,b\nx=y=5\nx+=1\nx,y', '2 1\n6 5')
# --- quantifiers and arrays
t('sum x<1000, x%3==0 or x%5==0: x\ncount n in 2..10000: all d in 2..=sqrt n: n%d\nargmax i<10: -(i-6)**2\nany i<100: i*i==81\nall i<100: i*i!=82', '233168\n1229\n6\n1\n1')
t('a=[3,1,2]\nsort a\na\nsum a,max a,min a,len a,prod a\na[0]=9\na,a[-1]\na[5]', '1 2 3\n3 1 2\n6 3 1 3 6\n9 1 2 2\nerror in line 7: index out of range')
t('a=[i<4 j<3: i*j]\na\na[-1,-1],a[1,2],a[1][2]\nmax a\nb=[j i: a[i,j]]\nb', '0 0 0\n0 1 2\n0 2 4\n0 3 6\n6 2 2\n6\n0 0 0 0\n0 1 2 3\n0 2 4 6'); t('n=30\na=[i<n j<n: i*j%7+1]\nb=[i<n j<n: i+2*j]\nc=[i j: sum k: a[i,k]*b[k,j]]\nsum c,c[3,5]', str(sum(sum((i*k % 7+1)*(k+2*j) for k in range(30)) for i in range(30) for j in range(30)))+' '+str(sum((3*k % 7+1)*(k+10) for k in range(30))))
t('n=70\ns=[1]*(n+1)\nfor i in 2..=sqrt n,s[i]: for j in i*i..=n by i: s[j]=0\nsum i in 2..=n: s[i]', '19'); t('a=[]\nfor i<5: a+=i*i\na,len a\na+=[7,8]\na.push(9)\na\npop a\na.pop(0)\na\ninsert(a,1,55)\na[1:3],a[:2],a[-2:]', '0 1 4 9 16 5\n0 1 4 9 16 7 8 9\n1 4 9 16 7 8\n1 55 1 55 7 8' if 0 else None)
t('a=[0]*3\nb=[[0]*2 ]*1\nc=[i<2: [0]*3]\nc[1][2]=5\nc\na+[1,2]', '0 0 0\n0 0 5\n0 0 0 1 2'); t('a=[5,3,9]\nfor i,x in a: i,x\nsort x in a: -x\nsort i<3: a[i]\nargmin a,argmax a\nargmax x in a: -x', '0 5\n1 3\n2 9\n9 5 3\n1 0 2\n1 2\n3')
t('a=[x in [5,6,7],x!=6: x*2]\na\n[i<3,i!=1: i]\nrev a\n5 in a,10 in a', '10 14\n0 2\n14 10\n0 1'); t('b=u8[4]\nb[1]=255\nb[2]=256\nb\nf=f32[2]\nf[0]=.1\nf[0]', '0 255 0 0\n0.10000000149011612')
t('max x in [1]: x\nmax x in [1],x>5: x', '1\nerror in line 2: empty list'); t('a=[1,2]\nfor i<3: a[i]=7\na', 'error in line 2: index out of range'); t('n=arg\na=[0]*5\nfor i<n:\n if i<5: a[i]=i\nsum a', '10', '', ('9',))
t('x=len args\n1//x', 'error in line 2: division by zero'); t('a=[]\npop a', None); t('sort ["pear","fig","apple","figs",""]\nsort [2.5,-1.0,0.0]', ' apple fig figs pear\n-1 0 2.5'); t('a=[(2,"b"),(1,"z"),(2,"a")]\nsort a\nfor n,s in a: n,s\na[1][1]', '1 z\n2 a\n2 b\n2 b\n1 z\n2 a\nz')
# --- strings
t('s="hello world"\nlen s,s[0],s[-1],s[1:4],s[:2],s[6:]\ns.upper(),s.replace("o","0"),s.find("wor"),s.find("x")\n"wor" in s,"x" in s\ns.split(),len s.split("l")\n"a,b,,c".split(",").join("-")\ns*2\ns+"!"==("hello world"+"!")', '11 104 100 ell he world\nHELLO WORLD hell0 w0rld 6 -1\n1 0\nhello world 4\na-b--c\nhello worldhello world\n1')
t('trim "  x y \\n",starts("abc","ab"),ends("abc","bc"),rev "abc",chr 65,str 5+"x",bytes([72,105])\n"a"<"b","abc"<"abd","ab"<"a"\nfor c in "hi": c\nx=5\n"{{{x}}} {x>3?"y":"n"}"', 'x y 1 1 cba A 5x Hi\n1 1 0\n104\n105\n{5} y')
t('s=""\nfor i<5: s+=str i\ns\nt=s\ns+="a"\nt+="b"\ns,t', '01234\n01234a 01234b'); t('"caf\u00e9",len "\u00e9"', 'caf\u00e9 2'); t('s="abc"\ns[3]', 'error in line 2: index out of range'); t('int "12a"', 'error in line 1: not a number')
# --- maps
t('m={}\nm["a"]=1\nm["b"]+=2\nm["a"]+=5\nm["a"],m["b"],m["zz"],len m\n"a" in m,"q" in m\nfor k in sort keys m: k,m[k]\ndel(m,"a")\nlen m,m["a"]\nm', '6 2 0 2\n1 0\na 6\nb 2\n1 0\nb 2')
t('m={i<0: 1}' if 0 else 'm={3:"x",5:"y"}\nm[3]+m[5],sort keys m,sort vals m\nsort k in m: -k', 'xy 3 5 x y\n5 3'); t('m={}\nfor i<1000: m[i*7919%1009]=i\nsum k in m: m[k]\nfor i<500: del(m,i)\nlen m,sum keys m\nfor i<1000: m[i]+=1\nlen m', None)
t('m={}\nm[1,2]=5\nm[2,1]+=3\nm[1,2],m[2,1],m[0,0],(1,2) in m\ng={}\nfor w in ["a","bb","cc","d"]: \n if not len w in g: g[len w]=[]\n g[len w]+=w\ng[1],g[2]', '5 3 0 1\na d bb cc')
t('m={}\nfor l in lines:\n for w in l.split(): m[w]+=1\nfor w in sort(k in m: (-m[k],k)): "{w} {m[w]}"', 'b 3\na 2\nc 2\ndd 1', 'b a b  c\nc b dd\n a')
t('''m={}
o=[0]*500
x=1
bad=0
for t<60000:
 x=(x*1103515245+12345)%2**31
 k=x>>8&255
 q=x>>20&3
 if q==0:
  del(m,k*7)
  o[k]=0
 else:
  m[k*7]+=q
  o[k]+=q
 if t%5000==0: for i<256: bad+=m[i*7]!=o[i]
bad,len m==(count i<256: o[i]),sum(k in m: m[k])==sum o
s={}
for t<20000:
 x=(x*1103515245+12345)%2**31
 k="k{x>>8&127}"
 if x>>20&1: s[k]+=1
 else: del(s,k)
 if t%1000==0: bad+=count(k in s: s[k]<1)
bad
t={}
for i<30: for j<30: t[i,j]=i*j
for i<30: del(t,(i,i))
len t,sum k,v in t: v
u=copy t
del(u,(1,2))
len t,len u,(1,2) in t,(1,2) in u''', '0 1 1\n0\n870 180670\n870 869 1 0')
# --- structs
t('struct Node l r\nmk(d)=d?Node(mk(d-1),mk(d-1)):Node(nil,nil)\nck(n)=n.l?1+ck(n.l)+ck(n.r):1\nck(mk(10))\nsum i<20: ck(mk(i%5))', '2047\n%d' % sum(2**(i % 5+1)-1 for i in range(20)))
t('struct Tree v l r\nins(t,x)=\n if t==nil: return Tree(x,nil,nil)\n if x<t.v: t.l=ins(t.l,x)\n else: t.r=ins(t.r,x)\n t\nwalk(t)=\n if t:\n  walk(t.l)\n  t.v\n  walk(t.r)\nt=nil\nfor x in [3,1,2,9,5]: t=ins(t,x)\nwalk(t)', '1\n2\n3\n5\n9')
t('struct P x y name\np=P(1,2.5,"n")\np.x+=4\np.y*=2\nq=p\nq.name="z"\np.x,p.y,p.name,p==q,p==P(1,2,"")\np', '5 5 z 1 0\n5 5 z'); t('struct Q a\nq=nil\nif 0: q=Q(1)\nq.a', None)
# --- memory: regions must never free something still in use
t('keep=[]\nfor i<1000:\n t=[j<10: i+j]\n if i%100==0: keep+=t\nlen keep' if 0 else 'keep=[]\nfor i<1000:\n t=[j<10: i+j]\n if i%100==0: keep.push(t)\nsum a in keep: sum a\nkeep[3]', str(sum(sum(i+j for j in range(10)) for i in range(0, 1000, 100)))+'\n300 301 302 303 304 305 306 307 308 309')
t('best=""\nm={}\nfor i<300:\n s="k{i}"\n if s>best: best=s\n m[s]=s+"v"\n last=s\nbest,last,m["k77"],len m', 'k99 k299 k77v 300'); t('struct N v next\nh=nil\nfor i<100:\n junk=[i]*50\n h=N(sum junk,h)\ns=0\nwhile h:\n s+=h.v\n h=h.next\ns', str(sum(i*50 for i in range(100))))
t('g=[i<5: []]\nfor i<100:\n t="x"*i\n g[i%5]+=t\n if i%10==0: g[0]=[t]\nsum a in g: sum s in a: len s', None); t('f(n)=\n r=[]\n for i<n:\n  u=[k<i: k*k]\n  r+=sum u\n r\nx=0\nfor q<50:\n a=f(q)\n x+=len a\n b=f(3)\n if a: x+=a[-1]\nx,b', None)
t('s=""\nfor i<2000:\n s+="{i%10}"\n t=s[-3:]+"q"\nlen s,s[1995:],t', '2000 56789 789q'); t('a=[i<3: "n{i}"]\nfor r<100:\n b=[x in a: x+"!"]\n a=[x in b: x[:-1]]\na', 'n0 n1 n2'); t('w={}\nfor l in lines:\n p=l.split(",")\n w[p[0]]=p\nw["b"][1],len w', '20 3', 'a,10\nb,20\nc,30')
t('o=[]\nfor i<40:\n for j<40:\n  s="{i}-{j}"\n  if i==j: o+=s\n  c=[j,i]\n  if j==0: d=c\nlen o,o[7],d', '40 7-7 0 39'); t('swap2(a)=\n t=a[0]\n a[0]=a[1]\n a[1]=t\nz=["a","b"]\nfor i<5:\n z[0]=z[0]+"x"\n swap2(z)\nz', None)
t('''struct T k l r
ins(t,k)=
 if t==nil: return T(k,nil,nil)
 junk=[i<5: k+i]
 if k<t.k: t.l=ins(t.l,k)
 elif k>t.k: t.r=ins(t.r,k)
 if sum junk<0: "never"
 t
del1(t,k)=
 if t==nil: return t
 if k<t.k:
  t.l=del1(t.l,k)
  return t
 if k>t.k:
  t.r=del1(t.r,k)
  return t
 if t.l==nil: return t.r
 if t.r==nil: return t.l
 m=t.r
 while m.l: m=m.l
 t.k=m.k
 t.r=del1(t.r,m.k)
 t
lst(t,a)=
 if t:
  lst(t.l,a)
  a+=t.k
  lst(t.r,a)
t=nil
x=7
s={}
for i<600:
 x=(x*1103515245+12345)%2147483648
 k=x//65536%100
 if i%3: t=ins(t,k); s[k]=1
 else: t=del1(t,k); del(s,k)
a=[]
lst(t,a)
b=sort keys s
len a==len b and all i: a[i]==b[i]''', '1')
t('''struct N k v p n
g={}
h=N("",[0],nil,nil)
h.p=h
h.n=h
x=3
for t<900:
 x=(x*48271)%2147483647
 k="key{x%60}"
 e=g[k]
 if e:
  e.v+=t
  e.p.n=e.n
  e.n.p=e.p
 elif len g>=20:
  e=h.n
  h.n=e.n
  e.n.p=h
  del(g,e.k)
  e.k=k
  e.v=[t]
  g[k]=e
 else:
  e=N(k,[t],nil,nil)
  g[k]=e
 e.p=h.p
 e.n=h
 h.p.n=e
 h.p=e
c=0
w=0
e=h.n
while e!=h:
 c+=1
 w+=sum(e.v)*c
 if g[e.k]!=e: "broken"
 e=e.n
c,len g,w''', None)
t('''b=[]
c={}
z=""
best=[0]
for i<400:
 u=[j<i%7: "{i}.{j}"]
 if i%5==0: b.push(u)
 for w in u:
  if len w>4: c[w]=[w+"!",str i]
 z+=str(i%10)
 if len u>len best: best=[w in u: len w]
 if i%50==49: b=[q in b: q[:3]]
 p,q=[i],"s{i}"
sum a in b: len a
sum a in b: sum w in a: len w
len c,c["399.0"],best,len z,z[-5:],p,q
sum k in c: len c[k][0]''', None)
t('''f(n)=
 r=[]
 for i<n:
  t=[k<i: str k]
  r+=join(t,"")
 r
g(n)=n<2?[n]:g(n-1)+[x in g(n-2): x+1]
a=[]
for i<30:
 q=f(i%9)
 a+=q
 h=g(i%8)
 a+=str(sum h)
len join(a,",")
a[-1],a[17]''', None)
t('''m={}
for i<50:
 m[i%5,i%3]+=i
 l=m[9,i%4]
 k=[i,i+1]
n={}
for i<300:
 if not i%11 in n: n[i%11]=[]
 n[i%11]+=(i,"v{i}")
s=0
for k in n: for a,b in n[k]: s+=a*len b
s,sum k in m: m[k]''', None)
# --- input and output
t('sum x in ints: x', '6', '1,2\n 3\n'); t('sum x in ints: x', 'error in line 1: not a number', '1 2x 3'); t('for l in lines: len l,l', '2 ab\n0 \n3 xyz', 'ab\n\nxyz'); t('s=input\nlen s\ns.split("\\n")[1]', '7\ncd', 'ab\ncd\ne'); t('n=arg\nn*2,len args', '14 1', '', ('7',)); t('a=line\nb=line\nb+a', 'yx', 'x\ny\n')
t('put "a"\nput 5\nput "{1+1}\\n"\nx=[1,2]\n"{x} {(1,2)}"', 'a52\n1 2 1 2'); t('count c in input: c==10', '3', 'a\nb\n\n'); t('for w in words: put w[0:1]', 'abc', 'aa bb\ncc'); t('sort words', 'a b c', 'c a b')
big = random.Random(3); nums = [big.randrange(-10**12, 10**12) for _ in range(3000)]; t('a=sort ints\na[0],a[1500],a[-1],sum a', f'{sorted(nums)[0]} {sorted(nums)[1500]} {max(nums)} {sum(nums)}', ' '.join(map(str, nums)))
lw = ['w%d' % big.randrange(400) for _ in range(5000)]
from collections import Counter
cn = Counter(lw); top = sorted(cn, key=lambda k: (-cn[k], k))[:5]; t('c={}\nfor w in words: c[w]+=1\nfor w in (sort k in c: (-c[k],k))[:5]: "{w} {c[w]}"', '\n'.join(f'{w} {cn[w]}' for w in top), ' '.join(lw)); t('c={}\nfor w in words: c[w]+=1\nk=sort k in c: (-c[k],k)\nk[:5]', ' '.join(top), '\n'.join(lw))
# strings growing in place while regions begin and end (j3 lost its last character when a reserve grew across the start of a region)
t('use json\na=[i<2: json "[1.5,[2,3],\\"ab\\"]"]\nstr J(6,0,0.0,"",a,[])\nstr json "[1.5,[2,3],\\"ab\\"]"\nstr json "{{\\"a\\":1,\\"b\\":[true]}}"\n', '[[1.5,[2,3],"ab"],[1.5,[2,3],"ab"]]\n[1.5,[2,3],"ab"]\n{"a":1,"b":[true]}')
t('out=""\nesc(s)=\n global out\n out+="<"\n a=0\n for i,c in s: if c<32: a=i\n out+=s[a:]\n out+=">"\ndump(d)=\n global out\n if d==0: esc "ab"\n else:\n  out+="["\n  for i<3:\n   if i: out+=","\n   dump(d-1)\n  out+="]"\nshow(d)=\n global out\n out=""\n dump d\n out\nshow 1\nshow 2\nshow 3\n', '[<ab>,<ab>,<ab>]\n[[<ab>,<ab>,<ab>],[<ab>,<ab>,<ab>],[<ab>,<ab>,<ab>]]\n[[[<ab>,<ab>,<ab>],[<ab>,<ab>,<ab>],[<ab>,<ab>,<ab>]],[[<ab>,<ab>,<ab>],[<ab>,<ab>,<ab>],[<ab>,<ab>,<ab>]],[[<ab>,<ab>,<ab>],[<ab>,<ab>,<ab>],[<ab>,<ab>,<ab>]]]')
t('f(k)=\n t="x"\n t+="yy"\n for j<5:\n  v=[str(j+k)]\n  t+="0123456789abcdefghijklmnopqrstuvw{v[0]}"\n  w=["zz{j}zzzzzzzzzzzzzzzzzzzzzzzzzzz"]\n  if len w[0]<9: t="no"\n t\nf 3\nf 4\n', 'xyy0123456789abcdefghijklmnopqrstuvw30123456789abcdefghijklmnopqrstuvw40123456789abcdefghijklmnopqrstuvw50123456789abcdefghijklmnopqrstuvw60123456789abcdefghijklmnopqrstuvw7\nxyy0123456789abcdefghijklmnopqrstuvw40123456789abcdefghijklmnopqrstuvw50123456789abcdefghijklmnopqrstuvw60123456789abcdefghijklmnopqrstuvw70123456789abcdefghijklmnopqrstuvw8')
t('struct B s\nb=B("")\nadd(x)=\n b.s+=x\nfor i<3:\n b.s=""\n add "pq"\n for j<6:\n  c=[j,j+1]\n  add "0123456789abcdefghijklmnopqrstuvw"\n  add str(c[1])\n b.s\n', 'pq0123456789abcdefghijklmnopqrstuvw10123456789abcdefghijklmnopqrstuvw20123456789abcdefghijklmnopqrstuvw30123456789abcdefghijklmnopqrstuvw40123456789abcdefghijklmnopqrstuvw50123456789abcdefghijklmnopqrstuvw6\npq0123456789abcdefghijklmnopqrstuvw10123456789abcdefghijklmnopqrstuvw20123456789abcdefghijklmnopqrstuvw30123456789abcdefghijklmnopqrstuvw40123456789abcdefghijklmnopqrstuvw50123456789abcdefghijklmnopqrstuvw6\npq0123456789abcdefghijklmnopqrstuvw10123456789abcdefghijklmnopqrstuvw20123456789abcdefghijklmnopqrstuvw30123456789abcdefghijklmnopqrstuvw40123456789abcdefghijklmnopqrstuvw50123456789abcdefghijklmnopqrstuvw6')
t('bad=0\nfor i<40:\n t="x"\n t+="yy"\n w="xyy"\n for j<4000:\n  t+="0123456789abcdefghijklmnopqrstuvwxyz{j%10}"\n  u="zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz{j}"\n  if t[len t-1]!=48+j%10 or u[0]!=\'z\': bad+=1\n for j<4000: if t[3+37*j+36]!=48+j%10 or t[3+37*j]!=\'0\': bad+=1\n if len t!=3+37*4000: bad+=1\nbad\n', '0')
# tables referring to themselves while they are filled
t('a,b=lines\nd=[i<=len a,j<=len b: i*j?min(d[i-1,j]+1,d[i,j-1]+1,d[i-1,j-1]+(a[i-1]!=b[j-1])):i+j]\nd[-1,-1]\n', '0', 'd\nd')
t('a,b=lines\nd=[i<=len a,j<=len b: i==0 or j==0?0:a[i-1]==b[j-1]?d[i-1,j-1]+1:max(d[i-1,j],d[i,j-1])]\nd[-1,-1]\n', '1', 'd\nd')
t('a,b=lines\nd=[i<=len a,j<=len b: i*j?min(d[i-1,j]+1,d[i,j-1]+1,d[i-1,j-1]+(a[i-1]!=b[j-1])):i+j]\nd[-1,-1]\n', '39', 'd\nbbdbadcbaaddbaaaabbadcdbbcdaadcdaccbcaaa')
t('a,b=lines\nd=[i<=len a,j<=len b: i==0 or j==0?0:a[i-1]==b[j-1]?d[i-1,j-1]+1:max(d[i-1,j],d[i,j-1])]\nd[-1,-1]\n', '1', 'd\nbbdbadcbaaddbaaaabbadcdbbcdaadcdaccbcaaa')
t('a,b=lines\nd=[i<=len a,j<=len b: i*j?min(d[i-1,j]+1,d[i,j-1]+1,d[i-1,j-1]+(a[i-1]!=b[j-1])):i+j]\nd[-1,-1]\n', '35', 'dacdaaabbaddddabccaccadabbaaaddbbdbbd\nda')
t('a,b=lines\nd=[i<=len a,j<=len b: i==0 or j==0?0:a[i-1]==b[j-1]?d[i-1,j-1]+1:max(d[i-1,j],d[i,j-1])]\nd[-1,-1]\n', '2', 'dacdaaabbaddddabccaccadabbaaaddbbdbbd\nda')
t('a,b=lines\nd=[i<=len a,j<=len b: i*j?min(d[i-1,j]+1,d[i,j-1]+1,d[i-1,j-1]+(a[i-1]!=b[j-1])):i+j]\nd[-1,-1]\n', '36', 'ddbaccabbdaabbdcaccdaaabbaccdbdbdbbcbbbbbddadaaaacbdcddcbabbdacb\nbaacddbaabccbacbdcbaadccaaadaccbaadcabccadadadaddaaaaacdcddddaac')
t('a,b=lines\nd=[i<=len a,j<=len b: i==0 or j==0?0:a[i-1]==b[j-1]?d[i-1,j-1]+1:max(d[i-1,j],d[i,j-1])]\nd[-1,-1]\n', '40', 'ddbaccabbdaabbdcaccdaaabbaccdbdbdbbcbbbbbddadaaaacbdcddcbabbdacb\nbaacddbaabccbacbdcbaadccaaadaccbaadcabccadadadaddaaaaacdcddddaac')
t('a,b=lines\nd=[i<=len a,j<=len b: i*j?min(d[i-1,j]+1,d[i,j-1]+1,d[i-1,j-1]+(a[i-1]!=b[j-1])):i+j]\nd[-1,-1]\n', '72', 'adabaddcaccbbbcddbcdcbdbbdbcbbbdcaacbaddcbdddcdcaacacccabddbacbbaadacabbdcbadabbccbdbaddbddbadcdcbaabbdacccacaadcdcdabadabcbdbdda\nbdcbccdbcbcdbdaadaadadabadddcbddbcddcabdacbaabbbacccbdadacbdaddbbbbbbcbccbbba')
t('a,b=lines\nd=[i<=len a,j<=len b: i==0 or j==0?0:a[i-1]==b[j-1]?d[i-1,j-1]+1:max(d[i-1,j],d[i,j-1])]\nd[-1,-1]\n', '60', 'adabaddcaccbbbcddbcdcbdbbdbcbbbdcaacbaddcbdddcdcaacacccabddbacbbaadacabbdcbadabbccbdbaddbddbadcdcbaabbdacccacaadcdcdabadabcbdbdda\nbdcbccdbcbcdbdaadaadadabadddcbddbcddcabdacbaabbbacccbdadacbdaddbbbbbbcbccbbba')
t('a,b=lines\nd=[i<=len a,j<=len b: i*j?min(d[i-1,j]+1,d[i,j-1]+1,d[i-1,j-1]+(a[i-1]!=b[j-1])):i+j]\nd[-1,-1]\n', '162', 'bbbacdaddbbdaabccacbadaaadbbbabbbcaabdaacdddcdbcaabbddccdbbaacadbcccabdbccdbdbbaccdaacabcccbdbaddbadaaabcddabdaaccccdadaadbddbdadddcdcccdcccaababddacdacabddcbaadbbaaddabacbacdbddcdcbcbbdaccccbcbbbbaaaccdaaabcaabbcddcbccdbaadbddcdbcbccbdcadcaadddcaacbacdccbbcccacdcdcdcbdbaccacddbcdbbbadcababcadacacac\nacaabadbbdcddcccbddaadcadadacaaddbbbdbcbddccadcacbbadadacabbcbbdbdbcdbcdcddcadbdabbdcabadcdbdbdbcbcbcabbabbbaccaddacabdbadbaddbcccdacdacabaddadaddbcadabbcdccdacbbdacccdcddaababbbbdadaababaddacdbbbddcdadcbaccbccd')
t('a,b=lines\nd=[i<=len a,j<=len b: i==0 or j==0?0:a[i-1]==b[j-1]?d[i-1,j-1]+1:max(d[i-1,j],d[i,j-1])]\nd[-1,-1]\n', '155', 'bbbacdaddbbdaabccacbadaaadbbbabbbcaabdaacdddcdbcaabbddccdbbaacadbcccabdbccdbdbbaccdaacabcccbdbaddbadaaabcddabdaaccccdadaadbddbdadddcdcccdcccaababddacdacabddcbaadbbaaddabacbacdbddcdcbcbbdaccccbcbbbbaaaccdaaabcaabbcddcbccdbaadbddcdbcbccbdcadcaadddcaacbacdccbbcccacdcdcdcbdbaccacddbcdbbbadcababcadacacac\nacaabadbbdcddcccbddaadcadadacaaddbbbdbcbddccadcacbbadadacabbcbbdbdbcdbcdcddcadbdabbdcabadcdbdbdbcbcbcabbabbbaccaddacabdbadbaddbcccdacdacabaddadaddbcadabbcdccdacbbdacccdcddaababbbbdadaababaddacdbbbddcdadcbaccbccd')
t('a,b=lines\nd=[i<=len a,j<=len b: i*j?min(d[i-1,j]+1,d[i,j-1]+1,d[i-1,j-1]+(a[i-1]!=b[j-1])):i+j]\nd[-1,-1],d[2,3],d[-1,0]\n', '3 2 6', 'kitten\nsitting')
t('f=[i<60: i<2?i:f[i-1]+f[i-2]]\nf[-1],f[10]\n', '956722026041 55', '')
t('w=[3,4,5,9,14]\nv=[3,4,4,10,15]\nk=[i<=5,c<=20: i==0?0:c<w[i-1]?k[i-1,c]:max(k[i-1,c],k[i-1,c-w[i-1]]+v[i-1])]\nk[5,20],k[3,12]\n', '19 11', '')
t('c=[n<30,k<30: k==0?1:n==0?0:c[n-1,k-1]+c[n-1,k]]\nc[29,14],c[5,2],c[2,5]\n', '77558760 10 0', '')
t('c=[n<25,k<13: k==0?1:n==0?0:c[n-1,k-1]+c[n-1,k]]\nc[-1,-1]\n', '2704156', '')
t('p=[i<9,j<9: i*j?(p[i-1,j]+p[i,j-1])/2+.25:1.]\np[-1,-1]\n', '4.2144775390625', '')
t('for r<3:\n q=[i<5: i?q[i-1]*2+r:1]\n q[-1]\n', '16\n31\n46', '')
t('a=[1,2,3]\na=[i<3: i?a[i-1]:9]\na\n', '9 1 2', '')
t('g(n)=\n u=[i<n: i<2?1:u[i-1]+u[i-2]]\n u[-1]\ng 5\ng 30\n', '5\n832040', '')
t('n=len args\nd=[i<n,j<n: i*j?d[i-1,j]+1:0]\nd[-1,-1]\n', 'error in line 3: index out of range', '')
t('s=[i<6: "{i}"+(i?s[i-1]:"")]\ns[-1]\n', '543210', '')
# index checks moved into loop bounds: early exits, growing lists, strides
t('n=len args+3\na=[i<n: (i+1)%3]\nx=0\nfor i<100:\n x+=a[i]\n if a[i]==0: break\nx\nf(b)=\n for i<100:\n  if b[i]==0: return i\n -1\nf a\ny=0\nfor i<100:\n if a[i]==0:\n  y=i\n  break\n y+=1\ny\nz=0\nfor i in 0..n by 2: z+=a[i]\nz\n', '3\n2\n2\n1')
t('a=[1]\nfor i<10:\n x=a[i]\n a.push(x+1)\nlen a,a[-1]\ngrow(q,v)=\n q.push(v)\nb=[5]\nfor i<4:\n y=b[i]\n grow(b,y*2)\nb\no=[0,0,0]\nfor i<5: o[i]=i\n', '11 11\n5 10 20 40 80\nerror in line 14: index out of range')
t('a=[1,2,3,4,5]\nfor i in 0..7 by 3: a[i+1]=9\na\n', 'error in line 2: index out of range')
t('a=[1,2,3,4,5]\nfor i in 0..5 by 3: a[i+1]=9\na\nfor i in 0..5 by 2,a[i]: a[i]\nfor i in -1..3:\n a[i]\n', '1 9 3 4 9\n1\n3\n9\nerror in line 6: index out of range')
t('s="3.14e+5-x"\nn=0\nfor c in s: n=n*2+(c in ".eE+-")\nn\nfor c in s: if c in "xyz": "x"\n300 in "a",-1 in "az",353 in "a",\'a\' in "az|",\'|\' in "az|",\'b\' in "az|",97 in "a~"\n', '154\nx\n0 0 0 1 1 0 1')
# every claim of SPEC.md
t('struct P x y\nP_add(a,b)=P(a.x+b.x,a.y+b.y)\nf(x,y)=x*y+1\ng(x)=\n if x>2: return x,1\n 0,x\np,q=g 5\np,q\nf(2,3),2.f(3)\n"{3.14159:8.2} {7:04} {255:x} {{}}"\nfor i<3,j<i,i%2==0: i,j\nsum i in 1..=4: i,sum [1,2,3]\ncount i<10,i%3==0\nsort i<4: -i\nsort w in ["bb","a","cc"]: (-len w,w)\nm=[i<2 j<3: i*3+j]\nm[1,2]\nfi=[i<9: i<2?i:fi[i-1]+fi[i-2]]\nfi\nargmax [3,9,2]\n7//-2,7%-2,1/4,2**10,-8>>1,-1>>>63,int("ff",16)\na=[1,2]\na+=3\na.push(4)\na+=[5,6]\na[1:3],a[-1],a[4:99]\na.pop(),len a,3 in a\na.insert(0,9)\na.swap(0,1)\na,rev a\nu=u8[3]\nu\ns="hello world"\ns[0],s[0:5],s.find("o"),s.find("o",5),s.split(" ")\ns.split(" ").join("-"),s.replace("l","L"),upper s,trim "  x ",s.starts("he"),chr 65\nc={}\nc[1,2]+=5\nc[1,2],c[3,4],len c\nh={"a":1}\nh["b"]+=2\nsort k in h: k\n"a" in h,get(h,"z",-1)\ndel(h,"a")\nlen h\nn={}\nn["x"][3]=4\nn["x"][3]\nv=P(1,2)+P(3)\nv.x,v.y\nt=tally [1,1,2]\nt[1],t[2]\nP(1)==nil\nany(i<5: i>3),all(i<5: i>3)\n', '5 1\n7 7\n    3.14 0007 ff {}\n2 0\n2 1\n10 6\n4\n3 2 1 0\nbb cc a\n5\n0 1 1 2 3 5 8 13 21\n1\n-4 -1 0.25 1024 -4 1 16\n2 3 6 5 6\n6 5 1\n1 9 2 3 4 5 5 4 3 2 9 1\n0 0 0\n104 hello 4 7 hello world\nhello-world heLLo worLd HELLO WORLD x 1 A\n5 0 1\na b\n1 -1\n1\n4\n4 2\n2 1\n0\n1 0')
t('use big\nuse md5\nuse json\nbig(2)**100\nmd5 "a"\nj=json "{{\\"k\\":[5,\\"z\\"]}}"\nj.at("k").a[0].i,j.at("k").a[1].s,str j\nx=big 5\nx*x-1\n', '1267650600228229401496703205376\n0cc175b9c0f1b6a831c399e269772661\n5 z {"k":[5,"z"]}\n24')
# bugs found by the general programs and the heap fuzzer
t('f(k)=[i<k: i]\nr=[]\nfor i<4:\n for j<3:\n  p=f(3)\n  p[0]=i*10+j\n  r+=[p+[7]]\nr[0]\nr[5]\nr[11]\ns=[]\nfor i<300: s+=["n{i}","m{i}"]\ns[1],s[299],s[599]\n', '0 1 2 7\n12 1 2 7\n32 1 2 7\nm0 m149 m299', "x y z")
t('P=[1.,2.,3.]\nK=[p in P: int p]\nf(s)=\n m=[c in s: c]\n for b in 0..len m by 2:\n  x=K[1]\n x\nf "abcd"\n', '2', "x y z")
t('P=[2,3]\nK=[p in P: p*2]\ng(s)=\n h=[i<2: P[i]]\n h[1]+K[1]\ng ""\n', '9', "x y z")
t('f(a)=\n _=pop a\n _="x"\n b,_=3,"q"\n b\nf [1,2]\n_=1\n_="s"\n_,c=[7,8]\nc\n', '3\n8', "x y z")
t('q=[i,w in words: "{w}{i}"]\nq\nsum i<0: 1.5\nsum(i<3: 1.5)\n', 'x0 y1 z2\n0\n4.5', "x y z")
t('m={}\nm[1].insert(0,5)\nm[1].insert(0,6)\nm[1]\n', '6 5', "x y z")
t('for i in 0..10 by 3: i\nby=2\nx=[1,2,3]\nsum i in 0..len x by by: i\nnot 5 in x,5 not in x,1 not in x and 2 in x\n', '0\n3\n6\n9\n2\n1 1 0', "x y z")
t('f()=\n r=[]\n for i<3: r+=[[i,7]]\n r\nq=f()\nq[0]\nq[2]\n', '0 7\n2 7', "x y z")
# complete programs of different kinds, expected output from Python
PD = os.path.dirname(os.path.abspath(__file__))+'/prog/'
rd = lambda f: open(PD+f, encoding='utf-8').read()
for q in sorted(x[:-3] for x in os.listdir(PD) if x.endswith('.mo')): t(rd(q+'.mo'), rd(q+'.want').rstrip('\n'), rd(q+'.in') if os.path.exists(PD+q+'.in') else '')
# sources of loops are evaluated once; repeating lists
t('n=0\nf(k)=\n global n\n n+=1\n "call {k}"\n [i<k: i*i]\n[x in f 3: x+1]\n[i,x in f 2: x+i]\n[c in "a"+"b": c]\ng()=\n "g"\n "xyz"\n[c in g(): c-\'x\']\nsum x in f 4: x\n[x in f 5,x>3: x]\n[x in [y in f 2: y+1]: x*2]\nsort x in f 3: -x\nfor x in f 2: x\nn\nmax(x in f 3: x)\nsum f 3\n', 'call 3\n1 2 5\ncall 2\n0 2\n97 98\ng\n0 1 2\ncall 4\n14\ncall 5\n4 9 16\ncall 2\n2 4\ncall 3\n4 1 0\ncall 2\n0\n1\n7\ncall 3\n4\ncall 3\n5')
t('a=[1,2,3]*4\na\nb=[0]*5\nb\nc=["x"]*3\nc\nd=[1.5]*9\nsum d\n[7]*0\nlen([1]*0)\ne=[256]*100000\nsum e\ng=[1,2,3]*100001\nsum g,g[-1],g[299999]\nh=u8[3]\nh[0]=5\nk=h*70000\nsum k,len k\n', '1 2 3 1 2 3 1 2 3 1 2 3\n0 0 0 0 0\nx x x\n13.5\n\n0\n25600000\n600006 3 3\n350000 210000')
# loops over maps, also when the body changes the map; narrow minimum and maximum; JSON quoting
t('m={}\nfor i<20: m[i]=i*i\nsum k,v in m: k*1000+v\ns={}\nfor i<9: s["k{i}"]=i\nsum k,v in s: len k+v\nt={}\nfor i<5 j<3: t[i,j]=i*j\nsum k,v in t: v+k[0]\nf={}\nf[1.5]=2\nf[0.]=3\nsum k,v in f: k*v\ne={}\nsum k,v in e: 1\nfor k in [7,8,9]: del(m,k)\nlen m\ncount k in m: 1\n', '192470\n54\n60\n3\n0\n17\n17')
t('a=u8[100]\nfor i<100: a[i]=i*7%251\nmax a,min a\nmax(i in 10..20: a[i]),min(i in 10..20: a[i])\nmax(i<100,a[i]<50: a[i])\nb=u16[70]\nfor i<70: b[i]=i*937%65521\nmax b,min(x in b: x)\nmax(c in "hello": c)\nmin(i<5: a[i])\nz=0\nmax(i<z: a[i])\n', '246 0\n133 70\n49\n64653 0\n111\n0\nerror in line 12: empty list')
t('m={}\nfor i<300: m[i]=i\nn=0\nfor k,v in m:\n if k%2: del(m,k)\n n+=1\nn>=150,len m\nfor k in keys m: del(m,k)\nlen m\ng={}\nfor i<200: g[i*i]=[i]\nfor k,v in g: v.push(k)\nsum k,v in g: len v+v[1]-k', None)
t('s="a\\"b\\\\c\\nd\\te\\x01f"\n"{s:q} {"":q} {"0123456789abcdef!":q}"\n', '"a\\"b\\\\c\\nd\\te\\u0001f" "" "0123456789abcdef!"')
# structs stored by value; recursion inside quantifiers
t('struct P x y\nstruct W x y\nstruct Q p n t\nP_add(a,b)=P(a.x+b.x,a.y+b.y)\nP_str(a)="<{a.x},{a.y}>"\nf(p)=p.x*10+p.y\na=[P(1,2),P(3,4)]\na+=P(5,6)\na.push(P(7,8))\nsum p in a: f p\nfor i,p in a: "{i} {p.x} {p.y}"\na[1]=P(9,9)\nswap(a,0,1)\nstr a[0],a[0]+a[2]\nq=Q(a[0],"nm",[1,2])\nq.p.x,q.n,q.t\nz=[i<3: Q(P(i,i*2),"s{i}",[i]*i)]\nz[2].p.y,z[2].n,len z[2].t\nm={}\nm["k"]=P(4,5)\nm["k"].x,m["zz"].y\ng={}\nfor p in a: g[p.x%2].push(p)\nlen g[1]\nb=sort p in a: (-p.x,p.y)\n[p in b: p.x]\nh(n)=\n r=[]\n for i<n: r+=W(i,"v{i}")\n r\nc=h 5\nc[4].y,c[0].y\nx=pop c\nx.x,len c\nc.insert(1,W(77,"ins"))\n[p in c: p.y]\nmax(p in a: p.x*p.y)\nstruct E d v\nw=[i<4: E(i*1.5,i)]\nsum e in w: e.d*e.v\nr=w[1:3]\nr[0].d,len r\nu=w+r\nlen u,u[-1].v\nstruct M a\nk=M(3)\nk.a+=1\nk.a\nstruct T v k\nt=T(1,[T(2,[]),T(3,[T(4,[])])])\ns(t)=t.v+sum(c in t.k: s c)\ns t\n', '180\n0 1 2\n1 3 4\n2 5 6\n3 7 8\n<9,9> <14,15>\n9 nm 1 2\n4 s2 2\n4 0\n4\n9 7 5 1\nv4 v0\n4 4\nv0 ins v1 v2 v3\n81\n21\n1.5 2\n6 2\n4\n10')
t('struct T v k\nd(t)=1+max(0,(len t.k?max(c in t.k: d c):0))\nd T(1,[T(2,[]),T(3,[T(4,[])])])\nw(t)="("+[c in t.k: w c].join("")+")"\nw T(1,[T(2,[]),T(3,[T(4,[])])])\nf(n)=n+(n>0?f(n-1):0)\nf 10\ng(n)=n?g(n//2)+"{n%2}":""\ng 10\nh(n)=.5+(n?h(n-1):0)\nh 3\n', '3\n(()(()))\n55\n1010\n2')
t('struct T v k\nt=T(1,[T(2,[]),T(3,[T(4,[])])])\ns(t)=t.v+sum(c in t.k: s c)\ns t\n', '10')
# lists that change while others of the same type are cached
t('f(a)=sum a\nk=[]\nt=0\nfor i<5:\n o=[]\n for j<i: o+=j\n t+=f o\n k+=[o]\nt,len k[3]\nq=[]\nz=[]\nfor i<4:\n q+=i\n z+=[q]\nlen z[0],len z[3]\ng(a)=\n r=[]\n for x in a: r.push(x*2)\n b=r\n r2=copy r\n b.push(1)\n len r,len b,len r2\ng [1,2,3]\nh(a,n)=\n w=[7]\n v=n?h(a,n-1):[1,2]\n for x in v: w+=x\n w[-1]+=1\n w\ny=h([1],3)\ny\nm=h([1],2)\nm+=5\nm[0],y[0],len m,len y\nc=[1,2]\nd=c\nc+=3\nlen d,d[2]\n', '10 3\n4 4\n4 4 3\n7 7 7 7 1 6\n7 7 6 6\n3 3')
# loops with and without index checks, literal lists on the stack
t('a=[i<20: i*7%11-5]\nb=[]\nfor i<20: b+=a[i]\nn=len b\ncount(i<n-1: b[i]<0 and b[i+1]>=0)\nsum(i<n: i>0?b[i-1]*b[i]:0)\nsum(i<n: i<n-1 and b[i+1]>0?b[i+1]:1)\ncount(i<n+5: i<n and b[i]>0)\nt=0\nfor i<n+3: if i<n: t+=b[i]\nt\nfor i<n: if b[i]>3: b[i]=3\nmax b\ns="abcabc"\ncount(i<len s: i+1<len s and s[i]==\'a\' and s[i+1]==\'b\')\nfor d in [(1,2),(3,4)]: for x in [d[0],d[1],7]: put "{x} "\n""\nr=[]\nfor q in ["a","b"+"c",str 5]: r+=q\nr\nfor i,x in [9,8,7]: put "{i}{x} "\n""\nfor l in [[1,2],[3]]: len l\nk=0\nfor x in [1,2,3,4]:\n if x==2: continue\n if x==4: break\n k+=x\nk\ncount(i<n+5: i<n+2 and b[i]>0)\n', '7\n-78\n38\n9\n-2\n3\n2\n1 2 7 3 4 7 \na bc 5\n09 18 27 \n2\n1\n4\nerror in line 30: index out of range')
# joining array expressions
t('[i<5: chr(97+i)].join("")\n[i<5: str i].join(",")\n[i<5: "{i}:{i*i:3}"].join(" ")\n[x in ["a","b","c"],x!="b": x].join("+")\n[i<4: i%2?"x":"yy"].join("-")\n[i<0: "q"].join(",")+"|"\nf(i)=\n "print {i}"\n chr(65+i)\n[i<3: f i].join("")\ng(i)=i*2\n[i<3: chr(65+g i)].join("")\n[i<3: "ab"+str i].join("/")\ns="hello"\n[i<len s: s[i:i+2]].join(".")\n[c in s: upper chr c].join("")\nx=[i<3: [j<=i: str(i*j)].join(" ")].join("\\n")\nx\n"{[i<3: chr(48+i)].join("")}!"\na=[3,4]\n[i<3: str a[i]].join(",")\n', 'abcde\n0,1,2,3,4\n0:  0 1:  1 2:  4 3:  9 4: 16\na+c\nyy-x-yy-x\n|\nprint 0\nprint 1\nprint 2\nABC\nACE\nab0/ab1/ab2\nhe.el.ll.lo.o\nHELLO\n0\n0 1\n0 2 4\n012!\nerror in line 21: index out of range')
# buffers of dead maps and lists inside older containers are reused with their real size
t('struct H m l s\nh=[i<4: H({},[],"")]\nt=0\nfor i<60:\n x=h[i%4]\n x.m={}\n x.l=[]\n for j<700:\n  x.m[j*7]=i+j\n  x.l.push("{i}:{j}")\n  if j%50==0: x.s="{x.l[-1]}-{len x.m}"\n for y in h: t+=len y.m+len y.l+(sum k,v in y.m: v%13)+len y.s\n if i%7==0: h[(i+1)%4]=H({},["{i}"],"n")\nt\n', '1312786')
t('b=[]\nc=""\nfor i<40:\n a=[]\n q=[0]\n for j<9000:\n  a.push((j,i,j*2))\n  q+=j\n c="{len a}{a[-1][2]}{q[-1]}"\n b.push(c)\nb[39],len b', '9000179988999 40')
# a variable of a loop condition that the loop sets first; names of files must not show up in lists of zeros
t('ch=1\nz=0\nwhile ch:\n ch=0\n z+=1\n if z<3: ch=1\nz\nf(n)=\n m=n\n while m>0:\n  n+=1\n  m=0\n n\nf 4\n', '3\n5')
t('n=int line\nwrite("dirty.tmp","")\na=u8[n]\nsum a\ns=read "dirty.tmp"\nb=u8[n]\nsum b,len s\n', '0\n0 0', '99\n')
t('a=[1,2,3]\nput pop a\nput "\\n"\nlen a\nf(x)=\n global n\n n+=1\n x+1\nn=0\nput chr f 64\nput f 3\nput "{f 4}\\n"\nn\n', '3\n2\nA45\n3')         # put evaluates its argument once
t('f(n)=\n t=[i<n, j<n: i==0 or j==0?0:t[i-1,j]>t[i,j-1]?t[i-1,j]:t[i,j-1]+(i*j%7==0)]\n t[-1,-1]\nf 300\nf 18', '299\n17')         # a table decided by its own cells
CFG = {'native': {}, 'small': dict(small=True), 'sse2': dict(cpu='x86-64'), 'stress': dict(stress=True), 'minor': dict(stress=(1, 1500)), 'gen': dict(stress=(160, 4000)), 'avx2': dict(cpu='x86-64-v3')}
def job(j):
    (src, want, inp, args), sel = j; res = {}; d = tempfile.mkdtemp()
    for c, o in CFG.items():
        if sel and c not in sel: continue
        try:
            M.build(src, d+'/t', **o); r = subprocess.run([d+'/t', *args], input=inp.encode(), capture_output=True, timeout=5, cwd=d); res[c] = (r.stdout+r.stderr).decode(errors='replace').rstrip('\n')
            if r.returncode not in (0, 101): res[c] += f' exit {r.returncode}'
        except Exception as e: res[c] = f'{type(e).__name__}: {str(e)[:900]}'
    shutil.rmtree(d, True); return src, want, res
if __name__ == '__main__':
    from multiprocessing import Pool
    v = '-v' in sys.argv; sel = [a for a in sys.argv[1:] if a != '-v']; bad = 0
    for src, want, res in Pool(os.cpu_count()).imap(job, [(x, sel) for x in T], 1):
        w = want if want is not None else next(iter(res.values())); fails = {c: q for c, q in res.items() if q != w}
        if fails or any('Err' in str(q)[:20] or 'Error' in str(q)[:20] for q in res.values()): bad += 1; print('FAIL', repr(src)[:300], '\n  want', repr(w)[:300], *(f'\n  {c}: {q[:500]!r}' for c, q in list(fails.items())[:2]))
        elif want is None and v: print('OK? ', repr(src)[:110], '->', repr(w)[:160])
    print(f'{len(T)-bad}/{len(T)} programs correct'); sys.exit(bad > 0)
