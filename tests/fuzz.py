"""Differential fuzzing: random integer/array programs, Mote (default and size optimised) against an independent evaluation in Python.
usage: fuzz.py [programs] [seed]"""
import sys, os, random, subprocess, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from run import M, CFG
WR = lambda v: (v + 2**63) % 2**64 - 2**63
class G:
    """builds an expression as Mote text plus a Python closure over an environment"""
    def __init__(s, r): s.r = r
    def e(s, vs, d):
        r = s.r
        if d == 0 or r.random() < .15:
            if r.random() < .6: v = r.choice(vs); return v, lambda E: E[v]
            c = r.choice([0, 1, 2, 3, 7, 10, 255, 1000, 65537, -1, -5, r.randrange(-10**6, 10**6)]); return f'({c})', lambda E: c
        k = r.randrange(14); a, f = s.e(vs, d-1); b, g = s.e(vs, d-1)
        if k < 6: o = '+-*&|^'[k]; F = {'+': lambda x, y: x+y, '-': lambda x, y: x-y, '*': lambda x, y: x*y, '&': lambda x, y: x & y, '|': lambda x, y: x | y, '^': lambda x, y: x ^ y}[o]; return f'({a}{o}{b})', lambda E: WR(F(f(E), g(E)))
        if k == 6: c = r.choice([1, 2, 3, 8, 10, 64, 97, -3]); return f'({a}//{c})', lambda E: WR(f(E)//c)
        if k == 7: c = r.choice([1, 2, 3, 8, 10, 64, 97, -3]); return f'({a}%{c})', lambda E: f(E) % c
        if k == 8: return f'({a}%(({b}&31)+1))', lambda E: f(E) % ((g(E) & 31)+1)
        if k == 9: return f'({a}//(({b}&63)+1))', lambda E: f(E)//((g(E) & 63)+1)
        if k == 10: o = r.choice(['<', '<=', '>', '==', '!=']); h, q = s.e(vs, d-1); F = {'<': lambda x, y: x < y, '<=': lambda x, y: x <= y, '>': lambda x, y: x > y, '==': lambda x, y: x == y, '!=': lambda x, y: x != y}[o]; w, z = s.e(vs, d-1); return f'({a}{o}{b}?{h}:{w})', lambda E: q(E) if F(f(E), g(E)) else z(E)
        if k == 11: o = r.choice(['min', 'max']); F = min if o == 'min' else max; return f'{o}({a},{b})', lambda E: F(f(E), g(E))
        if k == 12: c = r.randrange(0, 9); return f'({a}>>{c})', lambda E: f(E) >> c
        o = r.choice(['and', 'or']); return f'(({a}>0) {o} ({b}%3==1))', lambda E: int((f(E) > 0 and g(E) % 3 == 1) if o == 'and' else (f(E) > 0 or g(E) % 3 == 1))
def program(seed):
    r = random.Random(seed); g = G(r); src, want = [], []
    n = r.choice([5, 64, 100, 129, 200]); m = r.choice([3, 7, 40]); a, f = g.e(['i'], 2); src.append(f'a=[i<{n}: {a}]'); A = [f({'i': i}) for i in range(n)]
    for _ in range(3):
        t = r.randrange(6)
        if t == 0: b, f = g.e(['i', 'x'], 3); src.append(f'sum i<{n}: x=a[i]; {b}'); want.append(WR(sum(f({'i': i, 'x': A[i]}) for i in range(n))))
        if t == 1: b, f = g.e(['i', 'j'], 3); src.append(f'max i<{n}: sum j<{m}*2: {b}'); want.append(max(WR(sum(f({'i': i, 'j': j}) for j in range(2*m))) for i in range(n)))
        if t == 2:
            b, f = g.e(['i', 'c', 'x'], 2); src.append(f'sum i<{n}:\n x=i\n c=0\n while c<i%{m} and x<1000000:\n  x=abs({b})%1000003\n  c+=1\n x+c'); tot = 0
            for i in range(n):
                x, c = i, 0
                while c < i % m and x < 10**6: v = f({'i': i, 'c': c, 'x': x}); x = (WR(-v) if v < 0 else v) % 1000003; c += 1
                tot += x+c
            want.append(WR(tot))
        if t == 3: b, f = g.e(['i', 'x'], 3); src.append(f'count i<{n},a[i]%2: x=a[i]; {b}>i'); want.append(sum(f({'i': i, 'x': A[i]}) > i for i in range(n) if A[i] % 2))
        if t == 4: b, f = g.e(['i', 'j'], 3); src.append(f'argmax i<{n}: sum j<=i: {b}'); q = [WR(sum(f({'i': i, 'j': j}) for j in range(i+1))) for i in range(n)]; want.append(q.index(max(q)))
        if t == 5: b, f = g.e(['x', 'y', 'z'], 2); src.append(f'max(min(sum([i<{n}: x=a[(i+{n}-1)%{n}]; y=a[i]; z=a[(i+1)%{n}]; {b}]),2**62),-2**62)'); want.append(max(min(WR(sum(f({'x': A[(i-1) % n], 'y': A[i], 'z': A[(i+1) % n]}) for i in range(n))), 2**62), -2**62))
    return '\n'.join(src)+'\n', '\n'.join(map(str, want))
def job(seed):
    src, want = program(seed); d = tempfile.mkdtemp(); bad = []
    for c in (['native', 'sse2', 'avx2'][seed % 3], 'small'):
        try: M.build(src, d+'/t', **CFG[c]); o = subprocess.run([d+'/t'], capture_output=True, text=True, timeout=10); o = o.stdout.strip() if o.returncode == 0 else f'exit {o.returncode}'
        except Exception as e: o = f'{type(e).__name__} {str(e)[:300]}'
        if o != want: bad.append((c, o))
    return seed, src, want, bad
if __name__ == '__main__':
    from multiprocessing import Pool
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200; s0 = int(sys.argv[2]) if len(sys.argv) > 2 else 0; k = 0
    for seed, src, want, bad in Pool(os.cpu_count()).imap_unordered(job, range(s0, s0+n)):
        if bad:
            k += 1
            if k <= 4: print(f'--- seed {seed}\n{src}want {want.split()}', *(f'\n{c}: {o.split()[:40]}' for c, o in bad))
    print(f'{n-k}/{n} random programs agree with Python')
