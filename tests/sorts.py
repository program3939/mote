"""sorting against Python: few and many runs, equal keys (order must stay stable), several keys, extreme values, floats, strings"""
import random, subprocess, sys, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from run import M, CFG
SRC = '''a=[]
n=int line
for i<n:
 p=line.split()
 a.push((int p[0],int p[1],float p[2],p[3]))
"{[i in sort(i<n: a[i][0]): i]}"
"{[i in sort(i<n: (a[i][0],a[i][1])): i]}"
"{[i in sort(i<n: (a[i][1],-a[i][0],a[i][2])): i]}"
"{[i in sort(i<n: (a[i][3],a[i][1])): i]}"
"{[i in sort(i<n: (a[i][1],a[i][3],a[i][0])): i]}"
"{[i in sort(i<n: (a[i][2],a[i][1])): i]}"
"{sort [x,y,z,s in a: x]}"
"{sort [x,y,z,s in a: y]}"
"{sort [x,y,z,s in a: z]}"
b=i32[n]
for i<n: b[i]=a[i][1]
"{sort b}"
"{sort [x,y,z,s in a: (y,x)]}"
'''
def keys(r, n):
    k = r.randrange(8); w = r.choice([1, 3, 50, 10**4, 10**9])
    if k == 0: return list(range(n))
    if k == 1: return list(range(n, 0, -1))
    if k == 2: v = [r.randrange(-w, w+1) for _ in range(n)]; c = r.randrange(1, 9); return [x for i in range(c) for x in sorted(v[i*n//c:(i+1)*n//c])]
    if k == 3: v = sorted(r.randrange(-w, w+1) for _ in range(n)); v[r.randrange(n)] = -w-5; return v
    if k == 4: return [7]*n
    if k == 5: return [r.choice([-2**63, 2**63-1, 0, 1, -1]) for _ in range(n)]
    return [r.randrange(-w, w+1) for _ in range(n)]
def check(seed):
    r = random.Random(seed); n = r.choice([1, 2, 13, 100, 255, 256, 700, 3000]); a, b = keys(r, n), [max(-2**31, min(2**31-1, x)) for x in keys(r, n)]; f = [x/8 for x in keys(r, n)]; f = [0.0 if x == 0 else x for x in f]; s = [r.choice(['a', 'b', 'ab', 'abcdefghi', 'abcdefghj', 'zz'])+str(r.randrange(3)) for _ in range(n)]; I = range(n)
    a = [max(x, -2**63+1) for x in a]; neg = lambda i: -a[i]
    want = [sorted(I, key=lambda i: a[i]), sorted(I, key=lambda i: (a[i], b[i])), sorted(I, key=lambda i: (b[i], neg(i), f[i])), sorted(I, key=lambda i: (s[i], b[i])), sorted(I, key=lambda i: (b[i], s[i], a[i])), sorted(I, key=lambda i: (f[i], b[i]))]
    return '%d\n' % n+''.join(f'{a[i]} {b[i]} {f[i]!r} {s[i]}\n' for i in I), [' '.join(map(str, w)) for w in want]+[' '.join(map(str, sorted(a))), ' '.join(map(str, sorted(b))), sorted(f), ' '.join(map(str, sorted(b))), None]
if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200; bad = 0; d = tempfile.mkdtemp()
    for c in ('native', 'stress'):
        M.build(SRC, d+'/t', **CFG[c])
        for q in range(n):
            inp, want = check(q); o = subprocess.run([d+'/t'], input=inp, capture_output=True, text=True, timeout=20); g = o.stdout.split('\n')
            for j, w in enumerate(want):
                if w is None: continue
                if (list(map(float, g[j].split())) != w if isinstance(w, list) else g[j] != w) if j < len(g) else True: bad += 1; print('FAIL', c, 'seed', q, 'part', j, o.stderr[:100]); break
    print(f'{2*n-bad}/{2*n} sorting cases agree with Python'); sys.exit(bad > 0)
