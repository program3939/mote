"""everyday programs written twice, in Mote and in idiomatic Rust with the same algorithms, to find weak spots"""
import json, math, os, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); R = H+'/../..'; W = os.name == 'nt'; X = '.exe'*W; D = (os.environ.get('MOTE_TMP') or tempfile.gettempdir())+'/pairs'; os.makedirs(D, exist_ok=True)
def build(n):
    f = f'{D}/{n}-rust{X}'
    if not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(f'{H}/{n}.rs'): subprocess.run(['rustc', '--edition', '2021', '-Copt-level=3', '-Ctarget-cpu=native', '-Clto=fat', '-Ccodegen-units=1', '-Cpanic=abort', '-Cstrip=symbols', f'{H}/{n}.rs', '-o', f], capture_output=True)
    r = subprocess.run(([os.environ['MOTE']] if 'MOTE' in os.environ else [sys.executable, R+'/mote'])+['build', f'{H}/{n}.mo', '-o', f'{D}/{n}-mote{X}'], capture_output=True, encoding='utf-8'); return n, r.stderr[-300:]
if W:
    import ctypes; from ctypes import wintypes as wt; K = ctypes.WinDLL('kernel32')
    class Mem(ctypes.Structure): _fields_ = [('cb', wt.DWORD), ('faults', wt.DWORD)]+[(f, ctypes.c_size_t) for f in ('peak', 'ws', 'a', 'b', 'c', 'd', 'commit', 'peakcommit')]
    K.K32GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.POINTER(Mem), wt.DWORD]
def once(e):
    """wall clock in ms, peak memory in KB, exit code, output"""
    if not W:
        with tempfile.TemporaryFile() as o:
            t = time.perf_counter(); p = os.posix_spawn(e, [e], os.environ, file_actions=[(os.POSIX_SPAWN_DUP2, o.fileno(), 1)]); _, st, u = os.wait4(p, 0); t = time.perf_counter()-t; o.seek(0); return t*1e3, u.ru_maxrss, st, o.read()
    with tempfile.TemporaryFile() as o:
        t = time.perf_counter(); p = subprocess.Popen([e], stdout=o); p.wait(); t = time.perf_counter()-t; m = Mem(); m.cb = ctypes.sizeof(m); K.K32GetProcessMemoryInfo(int(p._handle), m, m.cb); o.seek(0); return t*1e3, m.peak//1024, p.returncode, o.read()
if __name__ == '__main__':
    a = sys.argv[1:]; N = int(a.pop(0)) if a and a[0].isdigit() else 4; sel = a or sorted(f[:-3] for f in os.listdir(H) if f.endswith('.mo')); g = []; res = {}
    for n, e in ThreadPoolExecutor(4).map(build, sel):
        if e.strip(): print(n, e)
    for n in sel:
        P = [f'{D}/{n}-{k}{X}' for k in ('rust', 'mote')]
        if not all(map(os.path.exists, P)): print(n, 'missing'); continue
        x, y = [], []
        for _ in range(N): x.append(once(P[0])); y.append(once(P[1]))
        r, m = min(q[0] for q in x), min(q[0] for q in y); ok = y[0][2] == 0 and x[0][3].split() == y[0][3].split(); g.append((r/m, x[0][1]/y[0][1], os.path.getsize(P[0])/os.path.getsize(P[1])))
        res[n] = dict(rust_ms=r, mote_ms=m, rust_kb=x[0][1], mote_kb=y[0][1], rust_bytes=os.path.getsize(P[0]), mote_bytes=os.path.getsize(P[1]), same=ok)
        print(f'{n:11} rust {r:7.1f}  mote {m:7.1f}  {r/m:5.2f}x  peak {x[0][1]:7} / {y[0][1]:7} KB  size {os.path.getsize(P[0]):7} / {os.path.getsize(P[1]):6}', '' if ok else f'DIFFERENT {x[0][3][:60]} {y[0][3][:60]}', flush=True)
    print('geomean Rust/Mote: speed %.2f, peak memory %.2f, size %.1f' % tuple(math.exp(sum(math.log(q[i]) for q in g)/len(g)) for i in range(3))); json.dump(res, open(D+'/result.json', 'w'), indent=1)
