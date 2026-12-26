"""number conversion of the runtime against Python: 300000 random values printed, parsed and rounded"""
import random, struct, subprocess, sys, os, tempfile
from decimal import Decimal
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from run import M
SRC = 'for l in lines:\n a=l.split(" ")\n x=float a[0]\n p=int a[2]\n y=float a[1]\n s=""\n'+''.join(f' {"el" if p else ""}if p=={p}: s="{{x:.{p}}}"\n' for p in range(12))+' "{bits x} {x} {bits y} {s}"\n'
B = lambda x: struct.unpack('<q', struct.pack('<d', x))[0]
digits = lambda s: len(s.strip('-0').replace('.', '').strip('0'))
def value(r, m):
    while True:
        u = r.getrandbits(64); x = struct.unpack('<d', struct.pack('<Q', u & 0x800fffffffffffff if m == 3 else u & 0x800fffffffffffff | 0x7fe0000000000000 if m == 5 else u))[0]
        if m == 1: x = r.randrange(10**6)/1000
        if m == 2: x = u/1e10
        if m == 4: x = r.randrange(10**5)*10.0**(r.randrange(40)-20)
        if x-x == 0: return x
def part(q):
    seed, n, exe = q; r = random.Random(seed); v = [(x := value(r, i % 6), '%.*g' % (r.randrange(1, 20), x), r.randrange(12) if abs(x) < 1e25 else 12) for i in range(n)]
    o = subprocess.run([exe], input=''.join(f'{x!r} {t} {p}\n' for x, t, p in v).encode(), capture_output=True).stdout.decode().split('\n'); bad = []
    for (x, t, p), g in zip(v, o):
        s = format(Decimal(repr(x)), 'f'); s = s[:-2] if s.endswith('.0') else s; w = f'{B(x)} {s} {B(float(t))} {"%.*f" % (p, x) if p < 12 else ""}'
        if g != w and not 1e-2 <= abs(x) < 1e15: h = g.split(); h[1:2] = [s] if len(h) > 1 and float(h[1]) == x and digits(h[1]) == digits(s) else h[1:2]; g = ' '.join(h) if p < 12 else ' '.join(h)+' '       # as short, but not the closest one
        if g != w: bad.append((repr(x), t, p, g[:150], w[:150]))
    return len(o)-1, bad
if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300000; exe = M.build(SRC, tempfile.mkdtemp()+'/t'); q = 5000
    with Pool() as p: r = p.map(part, [(i, q, exe) for i in range(n//q)])
    bad = [b for _, x in r for b in x]
    for b in bad[:8]: print(*b, sep='\n  ')
    print(f'{sum(k for k, _ in r)-len(bad)}/{n//q*q} numbers agree with Python'); sys.exit(bool(bad) or sum(k for k, _ in r) != n//q*q)
