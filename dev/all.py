"""all known tasks on one scoreboard: all.py label [-n runs] [tasks..]   Rust and Mote runs alternate; every label is compared with 'basis'"""
import os, sys, json, math, subprocess
from concurrent.futures import ThreadPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = os.environ['MOTE_TMP']; P = os.environ['PLB']+'/bench/algorithm'; H, H2 = S+'/hold', S+'/hold2'; D = S+'/all'; os.makedirs(D, exist_ok=True)
B = S+'/bench'; T = {}                                        # name: (source, rust binary, mote args, rust args, stdin, cwd)
for t in 'collatz edit ints life mandel matmul median nbody primes queens sieve sort spectral sumdiv words fib'.split(): T['v1.'+t] = (f'{S}/w_{t}.mo', f'{B}/{t}.rust', [], [], f'{B}/{t}.txt', None)
for t, a in {'nsieve': '12', 'binarytrees': '18', 'merkletrees': '17', 'nbody': '5000000', 'spectral': '4000', 'fasta': '2500000', 'knucleotide': P+'/knucleotide/2500000_in', 'fannkuch': '10', 'mandelbrot': '4000', 'pidigits': '4000', 'edigits': '100000', 'lru': '1000 1000000'}.items(): T['d.'+t] = (f'{R}/dev/{t}.mo', f'{S}/d2/target/release/{t}', a.split(), a.split(), '', None)
T['d.json'] = (f'{R}/dev/jsonserde.mo', f'{S}/d2/js/target/release/js', ['canada', '5'], ['canada', '5'], '', P+'/json-serde')
for t, (a, b) in {'nqueen': ('13', '13'), 'matmul': ('1500', ''), 'sudoku': ('', ''), 'bedcov': ('', ''), 'matmulk': ('1000', '1000'), 'primes': ('', ''), 'base64': ('', ''), 'bf': (H+'/benchmarks/brainfuck/bench.b q', H+'/benchmarks/brainfuck/bench.b'), 'jsonavg': ('/tmp/1.json', ''), 'related': (H+'/related_post_gen/posts.json /tmp/rel_mote.json', '')}.items(): T['h.'+t] = (f'{R}/holdout/{t}.mo', f'{S}/ho.{t}.rust', a.split(), b.split(), '', H+'/related_post_gen/rust' if t == 'related' else None)
I = open(H2+'/languages/levenshtein/input.txt').read().split()
for t, a in {'loops': ['40'], 'fibonacci': ['40'], 'levenshtein': I, 'treap': [], 'munchausen': [], 'leibniz': []}.items(): T['g.'+t] = (f'{R}/holdout2/{t}.mo', f'{S}/h2.{t}.rust', ['rounds.txt'] if t == 'leibniz' else a, a, '', H2+'/speed-comparison/src' if t == 'leibniz' else None)
def once(exe, a, inp, cwd):
    if exe.endswith('bf.rust'): exe, a = '/usr/bin/env', ['QUIET=1', exe]+a
    r = subprocess.run(['timeout', '60', S+'/d2/meas', inp if inp and os.path.exists(inp) else '/dev/null', exe]+a, capture_output=True, cwd=cwd); w, c, m, st = map(int, r.stderr.split()[-4:]) if r.returncode == 0 else (9e13, 0, 0, 1); return w/1e6, m, st, r.stdout
def key(b): return ' '.join(b.decode(errors='replace').split())[:300]
if __name__ == '__main__':
    a = sys.argv[1:]; label = a.pop(0); n = int(a.pop(1)) if a and a[0] == '-n' else 3; a = [x for x in a if x != '-n']; names = [t for t in T if not a or any(t.endswith(x) or t.startswith(x) for x in a)]
    f = D+f'/{label}.rust.json'; rust = json.load(open(f)) if os.path.exists(f) else {}; f2 = D+f'/{label}.json'; res = json.load(open(f2)) if os.path.exists(f2) else {}; base = json.load(open(D+'/basis.json')) if os.path.exists(D+'/basis.json') else {}
    def b(t):
        if os.path.exists(f'{D}/{t}'): os.unlink(f'{D}/{t}')
        r = subprocess.run([R+'/mote', 'build', T[t][0], '-o', f'{D}/{t}'], capture_output=True, text=True); return t, r.stderr[-300:] if r.returncode else ''
    for t, e in ThreadPoolExecutor(4).map(b, names):
        if e: print('BUILD', t, e)
    for t in [t for t in names if os.path.exists(f'{D}/{t}')]:
        src, rb, ma, ra, inp, cwd = T[t]
        q, w = [], []
        for _ in range(n): w.append(once(rb, ra, inp, cwd)); q.append(once(f'{D}/{t}', ma, inp, cwd))         # alternating, so that both see the same state of the machine
        rust[t] = [min(x[0] for x in w), min(x[1] for x in w), key(w[0][3])]; json.dump(rust, open(f, 'w'))
        if any(x[2] for x in q): print(f'{t:14} FAILED'); continue
        res[t] = [min(x[0] for x in q), min(x[1] for x in q), os.path.getsize(f'{D}/{t}'), key(q[0][3])]; o = base.get(t)
        print(f'{t:14} rust {rust[t][0]:8.1f}  mote {res[t][0]:8.1f}  {rust[t][0]/res[t][0]:6.2f}x', f'  basis {o[0]:8.1f} {o[0]/res[t][0]:5.2f}x' if o and label != 'basis' else '', '' if not o or o[3] == res[t][3] or t in ('h.base64', 'g.loops') else '  OUTPUT CHANGED', flush=True)
    json.dump(res, open(f2, 'w')); g = lambda v: math.exp(sum(map(math.log, v))/len(v)); ks = [t for t in names if t in res]
    print(f'geomean {g([rust[t][0]/res[t][0] for t in ks]):.3f} over {len(ks)}', f'  against basis {g([base[t][0]/res[t][0] for t in ks if t in base]):.3f}' if base else '', f' size {sum(res[t][2] for t in ks)/1024:.0f} KB')
