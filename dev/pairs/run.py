"""everyday programs written twice, in Mote and in idiomatic Rust with the same algorithms, to find weak spots"""
import os, sys, subprocess, math
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); R = H+'/../..'; D = os.environ['MOTE_TMP']+'/pairs'; os.makedirs(D, exist_ok=True); M = os.environ['MOTE_TMP']+'/d2/meas'
def build(n):
    if not os.path.exists(f'{D}/{n}.rust') or os.path.getmtime(f'{D}/{n}.rust') < os.path.getmtime(f'{H}/{n}.rs'): subprocess.run(['rustc', '--edition', '2021', '-Copt-level=3', '-Ctarget-cpu=native', '-Clto=fat', '-Ccodegen-units=1', '-Cpanic=abort', '-Cstrip=symbols', f'{H}/{n}.rs', '-o', f'{D}/{n}.rust'], capture_output=True)
    if os.path.exists(f'{D}/{n}.mote'): os.unlink(f'{D}/{n}.mote')
    r = subprocess.run([R+'/mote', 'build', f'{H}/{n}.mo', '-o', f'{D}/{n}.mote'], capture_output=True, text=True); return n, r.stderr[-300:]
def once(e): r = subprocess.run([M, '/dev/null', e], capture_output=True); w, c, m, st = map(int, r.stderr.split()[-4:]); return w/1e6, m, st, r.stdout
sel = sys.argv[1:] or sorted(f[:-3] for f in os.listdir(H) if f.endswith('.mo')); g = []
for n, e in ThreadPoolExecutor(4).map(build, sel):
    if e.strip(): print(n, e)
for n in sel:
    if not os.path.exists(f'{D}/{n}.mote') or not os.path.exists(f'{D}/{n}.rust'): print(n, 'missing'); continue
    x, y = [], []
    for _ in range(4): x.append(once(f'{D}/{n}.rust')); y.append(once(f'{D}/{n}.mote'))
    r, m = min(q[0] for q in x), min(q[0] for q in y); ok = y[0][2] == 0 and x[0][3].split() == y[0][3].split(); g.append(r/m)
    print(f'{n:11} rust {r:7.1f}  mote {m:7.1f}  {r/m:5.2f}x  RSS {x[0][1]:7} / {y[0][1]:7} KB', '' if ok else f'DIFFERENT {x[0][3][:60]} {y[0][3][:60]}', flush=True)
print(f'geomean {math.exp(sum(map(math.log, g))/len(g)):.2f}')
