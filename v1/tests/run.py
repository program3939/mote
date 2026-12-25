"""Every program is compiled several ways (AVX-512 lanes, AVX2 lanes, SSE, no lanes + bounds checks); all must print the expected text."""
import sys, os, subprocess, importlib.machinery, importlib.util, tempfile, random, math
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R)
l = importlib.machinery.SourceFileLoader('mote', R+'/mote'); sp = importlib.util.spec_from_loader('mote', l); M = importlib.util.module_from_spec(sp); l.exec_module(M)
def collatz(m):
    b = (-1, 0)
    for n in range(1, m):
        k, c = n, 0
        while k > 1: k = k//2 if k % 2 == 0 else 3*k+1; c += 1
        if c > b[0]: b = (c, n)
    return b
def lev(a, b):
    d = list(range(len(b)+1))
    for i, x in enumerate(a, 1):
        p = d; d = [i]
        for j, y in enumerate(b, 1): d.append(min(p[j]+1, d[j-1]+1, p[j-1]+(x != y)))
    return d[-1]
def mand(n, m):
    t = 0
    for y in range(n):
        for x in range(n):
            a = b = 0.; i = 0
            while i < m and a*a+b*b < 4: a, b = a*a-b*b+2*x/n-1.5, 2*a*b+2*y/n-1; i += 1
            t += i
    return t
rnd = random.Random(5); LEV = 'd=[i<=len a,j<=len b: i*j?min(d[i-1,j]+1,d[i,j-1]+1,d[i-1,j-1]+(a[i-1]!=b[j-1])):i+j]\nd[-1,-1]'
def word(n, k='abcd'): return ''.join(rnd.choice(k) for _ in range(n))
def life(n, t):
    g = [[int((x*y+x+7*y) % 5 == 0) for x in range(n)] for y in range(n)]
    for _ in range(t):
        s = lambda y, x: sum(g[(y+a) % n][(x+b) % n] for a in (-1, 0, 1) for b in (-1, 0, 1))
        g = [[int(s(y, x) == 3 or s(y, x) == 4 and g[y][x]) for x in range(n)] for y in range(n)]
    return sum(map(sum, g))
T = [
 ('"a\\tb"', '', 'a\tb'), ('-7//2,-7%2,7%-2,7//-2,-8//4,(-9)%4', '', '-4 1 -1 -4 -2 3'),
 ('1.5*2,2**-1,2**.5,10/4,1e3', '', '3.000000000 0.500000000 1.414213562 2.500000000 1000'),
 ('a=[3,1,2]\nsort a\nsum a,max a,min a,len a,prod a\na[0]=9\na', '', '1 2 3\n6 3 1 3 6\n9 1 2'),
 ('a=[i<4 j<3: i*j]\na\na[-1,-1],a[1,2]\nmax a', '', '0 0 0\n0 1 2\n0 2 4\n0 3 6\n6 2\n6'),
 ('n=0\nfor i<10,i%2:n+=i\nn', '', '25'), ('for i in 1..10 by 3: i\nfor i in 3..=5: i*i', '', '1\n4\n7\n9\n16\n25'),
 ('i=0\nwhile i<100: i+=7\ni', '', '105'), ('f(n)=n<2?n:f(n-1)+f(n-2)\nf(80)', '', '23416728348467685'),
 ('f(n)=n<2?1:n*f(n-1)\nf(20)', '', '2432902008176640000'), ('g(a,b)=b?g(b,a%b):a\ng(1071,462)', '', '21'),
 ('p(n,k)=n<0 or k<1?0:n==0?1:p(n,k-1)+p(n-k,k)\np(100,100)', '', '190569292'),
 ('count n in 2..10000: all d in 2..=sqrt n: n%d', '', '1229'), ('sum n in 2..5000, (all d in 2..=sqrt n: n%d): n', '', str(sum(n for n in range(2,5000) if all(n%d for d in range(2,int(n**.5)+1))))),
 ('argmax n in 1..20000:\n c=0\n while n>1:\n  n=n%2?3*n+1:n//2\n  c+=1\n c', '', str(collatz(20000)[1])),
 ('max n in 1..20000:\n c=0\n while n>1:\n  n=n%2?3*n+1:n//2\n  c+=1\n c', '', str(collatz(20000)[0])),
 ('n=%d\nsum y<n x<n:\n a=b=i=0\n while i<50 and a*a+b*b<4:\n  a,b=a*a-b*b+2*x/n-1.5,2*a*b+2*y/n-1\n  i+=1\n i' % 67, '', str(mand(67, 50))),
 ('n=37\na=[i<n j<n: i*j%7+1]\nb=[i<n j<n: i+2*j]\nc=[i j: sum k: a[i,k]*b[k,j]]\nsum c,c[3,5],c[36,36]', '', None),
 ('n=100\nu=[i<n: sum j<i: j*i]\nu[99],sum u', '', '%d %d' % (99*98*99//2, sum(i*i*(i-1)//2 for i in range(100)))),
 ('n=70\ns=[i<=n: i>1]\nfor i in 2..=sqrt n,s[i]: for j in i*i..=n by i: s[j]=0\nsum s\nsum i<=n,s[i]: i', '', '19\n568'),
 ('n=%d\ng=[y<n x<n: (x*y+x+7*y)%%5==0]\nfor t<5: g=[y x: s=sum a in -1..2 b in -1..2: g[(y+a)%%n,(x+b)%%n]; s==3 or s==4 and g[y,x]]\nsum g' % 41, '', str(life(41, 5))),
 ('sum ints', '1 2 -3 44444444444 x5\n-6', '44444444443'), ('a=sort ints\na[len a//2],a[0],a[-1]\nsum a', ' '.join(str(rnd.randrange(-10**6, 10**6)) for _ in range(5001)), None),
 ('a=sort ints\nb=sort [i: a[i]]\na[7],a[-1],a[0],len a\nb[7],b[len b-1]', ' '.join(str(rnd.randrange(-10**15, 10**15)) for _ in range(4000)), None),
 ('a=sort ints\na[len a//2],a[1],a[-1]', ' '.join(str(rnd.randrange(-10**15, 10**15)//10**rnd.randrange(15)) for _ in range(4001)), None),
 ('(tally words)[:3]', 'b a b  c\nc b dd\n a', 'b 3\na 2\nc 2'), ('count c in bytes: c==10', 'a\nb\n\nc', '3'), ('count w in words: len w>2', 'abc de fghi', '2'),
 ('for l in lines: len l, l', 'ab\n\nxyz', '2 ab\n0 \n3 xyz'), ('a=[1.5,2.5]\nb=a\nb[0]=7\na,b', '', '1.500000000 2.500000000 7.000000000 2.500000000'),
 ('f=[i<50: i<2?i:f[i-1]+f[i-2]]\nf[49]', '', '7778742049'), ('a=[x in ints,x>2: x*x]\na\nlen a', '1 2 3 4 5', '9 16 25\n3'),
 ('any i<100: i*i==81', '', '1'), ('all i<100: i*i!=82', '', '1'), ('x=3\nif x>5: "a"\nelse: "b"', '', 'b'),
 ('q(c,l,r)=\n s=c==255\n p=255&~(c|l|r)\n while p:\n  b=p&-p\n  p-=b\n  s+=q(c|b,(l|b)*2,(r|b)//2)\n s\nq(0,0,0)', '', '92'),
 ('v=[1,2,3]\nw=[i: v[i]*v[i]]\nfor t<3: w=[i: w[i]+v[i]]\nw', '', '4 10 18'), ('a=[i<10: i*i]\nb=a[2:5]\nb,len b\na[7:]', '', '4 9 16 3\n49 64 81'),
 ('max i<10: -i\nmin(3,4,-5),max(1,2.5)', '', '0\n-5 2.500000000'), ('ones 255,abs(-4),int 3.9,sqrt 16', '', '8 4 3 4.000000000'),
 ('k=[w<20: 0]\nfor i<20: k[i]=i\nk[5]', '', '5'),
 ('a=sort [i<100: (i*7919)%101/2]\na[0],a[99]', '', '0.000000000 50.000000000'),
]
for la, lb, al in [(0, 0, 'ab'), (1, 0, 'ab'), (0, 5, 'ab'), (1, 1, 'ab'), (3, 7, 'ab'), (64, 65, 'ab'), (300, 40, 'abc'), (40, 300, 'abc'), (333, 517, 'abcd'), (2048, 90, 'ab'), (2049, 30, 'abc'), (2500, 2300, 'abcd'), (90, 2600, 'ab')]:
    a, b = word(la, al), word(lb, al); T.append(('a,b=lines\n'+LEV, a+'\n'+b+'\n', str(lev(a, b))))
for i, (a, b, c) in enumerate(T):                                   # expected values for the random selections
    if a == 'a=sort ints\na[len a//2],a[1],a[-1]': q = sorted(map(int, b.split())); T[i] = (a, b, f'{q[len(q)//2]} {q[1]} {q[-1]}')
    if a.startswith('a=sort ints\nb='): q = sorted(map(int, b.split())); T[i] = (a, b, f'{q[7]} {q[-1]} {q[0]} {len(q)}\n{q[7]} {q[-1]}')
    if a.startswith('a=sort ints\na[len a//2],a[0]'): q = sorted(map(int, b.split())); T[i] = (a, b, f'{q[len(q)//2]} {q[0]} {q[-1]}\n{sum(q)}')
LCS = 'a,b=lines\nd=[i<=len a,j<=len b: i*j?(a[i-1]==b[j-1]?d[i-1,j-1]+1:max(d[i-1,j],d[i,j-1])):0]\nd[-1,-1]'
def lcs(a, b):
    d = [0]*(len(b)+1)
    for x in a:
        p = d; d = [0]
        for j, y in enumerate(b, 1): d.append(p[j-1]+1 if x == y else max(p[j], d[j-1]))
    return d[-1]
NW = LCS.replace('+1:max', '+2:max').replace('d[i-1,j],d[i,j-1])', 'd[i-1,j]-1,d[i,j-1]-1,d[i-1,j-1]-1)').replace('):0]', '):-i-j]')
def nw(a, b):
    d = [-j for j in range(len(b)+1)]
    for i, x in enumerate(a, 1):
        p = d; d = [-i]
        for j, y in enumerate(b, 1): d.append(p[j-1]+2 if x == y else max(p[j]-1, d[j-1]-1, p[j-1]-1))
    return d[-1]
for la, lb in ((7, 9), (300, 500), (2100, 700)):
    a, b = word(la), word(lb); T += [(LCS, a+'\n'+b+'\n', str(lcs(a, b))), (NW, a+'\n'+b, str(nw(a, b)))]
T.append(('n=9\nt=[i<n,j<n: i*j?(t[i-1,j]+t[i,j-1])*.5+i:i-j]\nt[-1,-1]', '', None))
CFG = {'avx512': dict(cpu='sapphirerapids'), 'avx2': dict(cpu='x86-64-v3'), 'sse4': dict(cpu='x86-64-v2'), 'sse2': dict(cpu='x86-64'), 'scalar': dict(cpu='x86-64', novec=True), 'check': dict(cpu='x86-64', check=True)}
def job(j):
    (src, inp, want), sel = j; res = {}; d = tempfile.mkdtemp()
    for c, o in CFG.items():
        if sel and c not in sel: continue
        try:
            M.build(src, d+'/t', **o); r = subprocess.run([d+'/t'], input=inp.encode(), capture_output=True, timeout=5); res[c] = r.stdout.decode().rstrip('\n') if r.returncode == 0 else f'exit {r.returncode}'
        except Exception as e: res[c] = f'{type(e).__name__}: {str(e)[:600]}'
    return src, want, res
if __name__ == '__main__':
    from multiprocessing import Pool
    sel = sys.argv[1:]; bad = 0
    for src, want, res in Pool(os.cpu_count()).imap(job, [(t, sel) for t in T], 1):
        w = want if want is not None else res.get('check'); fails = {c: v for c, v in res.items() if w is None or v != w.rstrip('\n')}
        if fails or 'Err' in str(w) or 'exit' in str(w): bad += 1; print('FAIL', repr(src)[:150], '\n  want', repr(w)[:200], *(f'\n  {c}: {v[:700]!r}' for c, v in fails.items()))
    print(f'{len(T)-bad}/{len(T)} programs correct in all configurations')
    sys.exit(bad > 0)
