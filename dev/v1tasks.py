"""the 17 tasks of Mote 1 (development tasks) on the current compiler against the foreign-style Rust versions: best of n alternating runs, outputs compared numerically"""
import os, subprocess, sys, math
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = os.environ['MOTE_TMP']+'/bench'; W = {'words': 'c=tally words\nfor w in (sort k in c: (-c[k],k))[:10]: "{w} {c[w]}"\n'}
def run(exe, inp):
    f = open(inp) if os.path.exists(inp) else subprocess.DEVNULL
    r = subprocess.run([B+'/meas', inp if os.path.exists(inp) else '/dev/null', exe], capture_output=True, text=True, timeout=30); t = r.stderr.strip().split('\n')[-1].split(); return float(t[0])/1e6, int(t[2]), r.stdout
def same(a, b):
    a, b = a.split(), b.split()
    def eq(x, y):
        try: return abs(float(x)-float(y)) <= 1e-8*max(1, abs(float(y)))
        except ValueError: return x == y
    return len(a) == len(b) and all(map(eq, a, b))
sel = sys.argv[1:]; g = []
for t in sorted(x[:-3] for x in os.listdir(R+'/v1/bench/mote')):
    if sel and t not in sel: continue
    src = B+f'/../w_{t}.mo'; open(src, 'w').write(W.get(t) or open(f'{R}/v1/bench/mote/{t}.mo').read()); exe = B+f'/../v2.{t}'
    r = subprocess.run([R+'/mote', 'build', src, '-o', exe], capture_output=True, text=True)
    if r.returncode: print(f'{t:9} NOT COMPILED {r.stderr.strip()[-90:]}'); continue
    m = []; q = []
    for i in range(5): m.append(run(exe, f'{B}/{t}.txt')); q.append(run(f'{B}/{t}.rust', f'{B}/{t}.txt'))
    a, b = min(x[0] for x in m), min(x[0] for x in q); g.append(b/a)
    print(f'{t:9} rust {b:8.1f} ms  mote {a:8.1f} ms  {b/a:6.2f}x  noise {max(x[0] for x in m)/a:.2f}/{max(x[0] for x in q)/b:.2f}  RSS {q[0][1]:6} / {m[0][1]:6} KB  size {os.path.getsize(exe):6}  {"ok" if same(m[0][2], q[0][2]) else "DIFFERENT OUTPUT"}', flush=True)
print(f'geomean {math.exp(sum(map(math.log, g))/len(g)):.2f}x')
