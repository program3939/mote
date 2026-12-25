"""test tasks of PROTOCOL.md: Mote against the unchanged foreign Rust programs.  run.py label [n] [tasks..]"""
import os, sys, subprocess, json, math, re
from concurrent.futures import ThreadPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = os.environ['MOTE_TMP']; H = S+'/hold'; B = H+'/benchmarks'
T = {'nqueen': (['13'], ['13'], 'plb2/src/rust/nqueen.rs'), 'matmul': (['1500'], [], 'plb2/src/rust/matmul.rs'), 'sudoku': ([], [], 'plb2/src/rust/sudoku.rs'), 'bedcov': ([], [], 'plb2/src/rust/bedcov.rs'),
     'matmulk': (['1000'], ['1000'], 'benchmarks/matmul/matmul.rs/src/main.rs'), 'primes': ([], [], 'benchmarks/primes/primes.rs/src/main.rs'), 'base64': ([], [], 'benchmarks/base64/base64.rs/src/bin/base64.rs'), 'bf': ([B+'/brainfuck/bench.b', 'q'], [B+'/brainfuck/bench.b'], 'benchmarks/brainfuck/bf.rs/src/main.rs'),
     'jsonavg': (['/tmp/1.json'], [], 'benchmarks/json/json.rs/src/json_value.rs'), 'related': ([H+'/related_post_gen/posts.json', '/tmp/rel_mote.json'], [], 'related_post_gen/rust/src/main.rs')}
def once(exe, a, cwd=None):
    if exe.endswith('bf.rust'): exe, a = '/usr/bin/env', ['QUIET=1', exe]+a          # about 1 ms for the extra exec
    r = subprocess.run([S+'/d2/meas', '/dev/null', exe]+a, capture_output=True, cwd=cwd); w, c, m, st = map(int, r.stderr.split()[-4:]); return w/1e6, m, st, r.stdout
def norm(b): return [x for x in (re.sub(rb'\d+\.\d+$', b'', l) for l in b.split(b'\n')) if x]          # times in the output of base64
def tokens(files): r = subprocess.run(['node', S+'/tok/tk.mjs']+files, capture_output=True, text=True); return r.stdout
if __name__ == '__main__':
    label = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 5; sel = sys.argv[3:] or list(T); res = {}
    list(ThreadPoolExecutor(4).map(lambda t: [subprocess.run([R+'/mote', 'build', f'{R}/holdout/{t}.mo', '-o', f'{S}/ho.{t}'+x]+f) for x, f in (('', []), ('.small', ['--small']))], sel))
    for t in sel:
        a, b, _ = T[t]; x, y = [], []; E, F = f'{S}/ho.{t}', f'{S}/ho.{t}.rust'; k = 1 if t == 'primes' and label == 'frozen' else n
        for i in range(n): x.append(once(F, b, H+'/related_post_gen/rust' if t == 'related' else None))
        for i in range(k): y.append(once(E, a))
        r, m = min(q[0] for q in x), min(q[0] for q in y); g = lambda v: sorted(v)[len(v)//2]
        if any(q[2] for q in x+y): print(f'{t:9} FAILED: exit status {[q[2] for q in x+y]}'); continue
        same = norm(x[0][3]) == norm(y[0][3]) or (t == 'related' and open('/tmp/rel_mote.json').read() == open(H+'/related_post_gen/related_posts_rust.json').read())
        res[t] = dict(rust=r, mote=m, noise=[max(q[0] for q in x)/r, max(q[0] for q in y)/m], rss=[g([q[1] for q in x]), g([q[1] for q in y])], size=[os.path.getsize(F), os.path.getsize(E), os.path.getsize(E+'.small')], same=same)
        print(f'{t:9} rust {r:8.1f} ms  mote {m:8.1f} ms  {r/m:6.3f}x  noise {res[t]["noise"][0]:.2f}/{res[t]["noise"][1]:.2f}  RSS {res[t]["rss"][0]:7} / {res[t]["rss"][1]:7} KB  size {res[t]["size"]}  {"ok" if same else "see output: "+str(y[0][3][:60])}', flush=True)
    V = list(res.values()); gm = lambda v: math.exp(sum(map(math.log, v))/len(v)); s = sorted(v['rust']/v['mote'] for v in V)
    print(f'speed geomean {gm(s):.2f} median {(s[len(s)//2]+s[(len(s)-1)//2])/2:.2f} range {s[0]:.3f}..{s[-1]:.2f}   RSS geomean {gm([(v["rss"][0]+1)/(v["rss"][1]+1) for v in V]):.2f}   size geomean {gm([v["size"][0]/v["size"][1] for v in V]):.0f}')
    json.dump(res, open(f'{R}/holdout/{label}.json', 'w'), indent=1)
