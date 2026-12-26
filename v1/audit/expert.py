"""Question 2: the best hand written Rust per task (algorithm and low level free, same output) against the frozen Mote compiler.
Huge pages: Mote requests them itself; Rust gets them through glibc's tunable, so that memory setup is equal."""
import sys, os, json, math, subprocess
from concurrent.futures import ThreadPoolExecutor
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A+'/../bench'); import bench; from bench import D, B, ALL
def build(n):
    for d, k in ((A+'/expert', 'xp'), (B+'/rust_tuned', 'tuned')):
        if os.path.exists(f'{d}/{n}.rs'): bench.rust(f'{d}/{n}.rs', f'{D}/{n}.{k}')
def once(exe, n, env=None):
    f = f'{D}/{n}.txt' if os.path.exists(f'{D}/{n}.txt') else '/dev/null'; r = subprocess.run([D+'/meas_env', f, exe], capture_output=True, env=env or {}); w, c, m, st = map(int, r.stderr.split()[-4:]); return w/1e9, r.stdout.decode().strip() if st == 0 else f'exit {st}'
if __name__ == '__main__':
    s = open(B+'/meas.c').read().replace('char *e[] = {0};', 'char **e = av; while (*e) e++; e++;'); open(D+'/meas_env.c', 'w').write(s); subprocess.run(['clang', '-O2', '-nostdlib', '-static', '-fno-builtin', '-fno-stack-protector', D+'/meas_env.c', '-o', D+'/meas_env'], check=True)
    N = [n for n in ALL if n not in ('hello', 'fib')]; list(ThreadPoolExecutor(4).map(build, N+['fib'])); H = {'GLIBC_TUNABLES': 'glibc.malloc.hugetlb=1'}; res = {}
    print(f'{"":10}{"idiomatic":>10}{"+hugepg":>9}{"expert":>9}{"+hugepg":>9}{"mote":>8}    idiom/mote  best rust/mote')
    for n in N:
        x = next((f'{D}/{n}.{k}' for k in ('xp', 'tuned') if os.path.exists(f'{D}/{n}.{k}') and (os.path.exists(f'{A}/expert/{n}.rs') if k == 'xp' else True)), None)
        ex = {'idio': (f'{D}/{n}.rust', None), 'idio_h': (f'{D}/{n}.rust', H), 'mote': (f'{D}/{n}.mote', None)}
        if x: ex |= {'xp': (x, None), 'xp_h': (x, H)}
        r = {k: [] for k in ex}; out = {}
        for _ in range(4):
            for k, (e, env) in ex.items(): t, o = once(e, n, env); r[k].append(t); out[k] = o
        t = {k: min(v) for k, v in r.items()}; best = min(v for k, v in t.items() if k != 'mote'); res[n] = dict(t=t, best=best, raw=r)
        print(f'{n:10}'+''.join(f'{t[k]*1e3 if k in t else 0:{w}.1f}' for k, w in (('idio', 10), ('idio_h', 9), ('xp', 9), ('xp_h', 9), ('mote', 8)))+f'{t["idio"]/t["mote"]:12.2f}{best/t["mote"]:14.2f}', '' if len(set(out.values())) == 1 else f'OUTPUT DIFFERS {out}', flush=True)
    gm = lambda v: math.exp(sum(map(math.log, v))/len(v)); print('geomean idiomatic/mote %.2f   best rust/mote %.2f   mote faster in %d of %d' % (gm([r['t']['idio']/r['t']['mote'] for r in res.values()]), gm([r['best']/r['t']['mote'] for r in res.values()]), sum(r['best'] > r['t']['mote'] for r in res.values()), len(res)))
    json.dump(res, open(A+'/expert.json', 'w'), indent=1)
