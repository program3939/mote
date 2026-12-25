"""Question 4a: tasks and Rust programs written by others (github.com/hanabi1224/Programming-Language-Benchmarks), compiler frozen beforehand.
All single threaded Rust variants of a task are built; reported are the simplest one (no SIMD, no special crates) and the fastest one."""
import sys, os, json, math, subprocess, shutil, re
from concurrent.futures import ThreadPoolExecutor
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A+'/../bench'); import bench; from bench import D, exact_rss
P = os.environ['PLB']+'/bench/algorithm'; H = D+'/holdout'; os.makedirs(H+'/src/bin', exist_ok=True)
TASK = {  # name: (rust dir, simple variant, all variants, measured input, check input)
 'nsieve': ('nsieve', '1', ['1', '2'], '12', '4'), 'fannkuch': ('fannkuch-redux', '1', ['1', '2-i', '3-i'], '10', '7'), 'nbody': ('nbody', '1', ['1', '2', '3', '4-i', '7-i'], '5000000', '1000'),
 'spectral': ('spectral-norm', '2', ['1', '2', '7', '8'], '4000', '100'), 'mandelbrot': ('mandelbrot', '8', ['8', '9'], '5000', '200'), 'lru': ('lru', '1', ['0-unsafe', '1', '2', '3'], '1000 3000000', '10 1000')}
def setup():
    open(H+'/Cargo.toml', 'w').write('[package]\nname="h"\nversion="0.1.0"\nedition="2021"\n[workspace]\n[dependencies]\nbitvec="1"\ngeneric-array="1"\nhashbrown="*"\nhashlink="*"\nindexmap="2"\nnumeric-array="*"\nmd5="*"\nlazy_static="1"\n[profile.release]\nlto="fat"\ncodegen-units=1\npanic="abort"\nopt-level=3\nstrip=true\n')
    for t, (d, _, vs, _, _) in TASK.items():
        for v in vs:
            s = open(f'{P}/{d}/{v}.rs').read()
            if t == 'mandelbrot': s = re.sub(r'let digest = md5::compute\(&?(\w+)\);', r'let digest: u32 = \1.iter().map(|b: &u8| b.count_ones()).sum();', s).replace('println!("{:x}", digest)', 'println!("{}", digest)'); assert 'md5' not in s
            open(f'{H}/src/bin/{t}-{v}.rs', 'w').write(s)
def norm(t, o):
    """Mote has no output formatting: compare numbers, not layout"""
    n = re.findall(r'-?\d+(?:\.\d+)?', o); return n[2:] if t == 'mandelbrot' and len(n) == 3 else n
def run(exe, t, inp):
    a = inp.split(); f = '/dev/null'
    if t == 'lru' and exe.endswith('.mote'): f = f'{H}/lru.{a[1]}'; open(f, 'w').write(inp+'\n'); a = []
    r = subprocess.run([H+'/meas_arg', f, exe]+a, capture_output=True); w, c, m, st = map(int, r.stderr.split()[-4:]); return w/1e9, r.stdout.decode() if st == 0 else f'exit {st}', m
if __name__ == '__main__':
    s = open(A+'/../bench/meas.c').read().replace('char *a[] = {av[2], 0};', 'char **a = av + 2;'); open(H+'/m.c', 'w').write(s); subprocess.run(['clang', '-O2', '-nostdlib', '-static', '-fno-builtin', '-fno-stack-protector', H+'/m.c', '-o', H+'/meas_arg'], check=True)
    setup(); r = subprocess.run(['cargo', 'build', '--release', '--keep-going'], cwd=H, env=dict(os.environ, RUSTFLAGS='-Ctarget-cpu=native', RUSTC_BOOTSTRAP='1'), capture_output=True, text=True)
    for l in re.findall(r'^error.*(?:\n.*){0,4}', r.stderr, re.M)[:6]: print(l)
    def bm(t): return t, subprocess.run([A+'/../mote', 'build', f'{A}/holdout/{t}.mo', '-o', f'{H}/{t}.mote'], capture_output=True, text=True).stderr
    for t, e in ThreadPoolExecutor(4).map(bm, TASK):
        if e: print('MOTE FAILS', t, e[-300:])
    res = {}; print(f'{"":11}{"simple":>9}{"fastest":>9} {"variant":9}{"mote ms":>9}   simple/mote fastest/mote')
    for t, (d, simple, vs, inp, chk) in TASK.items():
        ex = {v: f'{H}/target/release/{t}-{v}' for v in vs if os.path.exists(f'{H}/target/release/{t}-{v}')}; ex['mote'] = f'{H}/{t}.mote'
        if not os.path.exists(ex['mote']): continue
        want = norm(t, open(f'{P}/{d}/{chk.replace(" ", "_")}_out').read()) if t != 'mandelbrot' else norm(t, run(ex[min(ex)], t, chk)[1]); bad = {k: norm(t, run(e, t, chk)[1])[:6] for k, e in ex.items() if norm(t, run(e, t, chk)[1]) != want}
        ts = {k: [] for k in ex}; outs = {}
        for _ in range(3):
            for k, e in ex.items(): x = run(e, t, inp); ts[k].append(x[0]); outs[k] = norm(t, x[1])
        m = {k: min(v) for k, v in ts.items()}; b = min((k for k in m if k != 'mote'), key=m.get); res[t] = dict(t=m, simple=simple, best=b)
        print(f'{t:11}{m[simple]*1e3:9.1f}{m[b]*1e3:9.1f} {b:9}{m["mote"]*1e3:9.1f}{m[simple]/m["mote"]:12.2f}{m[b]/m["mote"]:12.2f}', '' if not bad else f'REFERENCE MISMATCH want {want[:4]} {bad}', '' if all(o == outs[simple] for o in outs.values()) else f'large outputs differ {[(k, o[:3]) for k, o in outs.items()]}', flush=True)
    gm = lambda v: math.exp(sum(map(math.log, v))/len(v)); print('geomean simple/mote %.2f  fastest/mote %.2f' % (gm([r['t'][r['simple']]/r['t']['mote'] for r in res.values()]), gm([r['t'][r['best']]/r['t']['mote'] for r in res.values()]))); json.dump(res, open(A+'/holdout.json', 'w'), indent=1)
