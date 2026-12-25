"""Build + verify + measure.  usage: bench.py [names...] ; writes results.json"""
import subprocess, os, sys, re, json, random, time, resource, statistics
from concurrent.futures import ThreadPoolExecutor
B = os.path.dirname(os.path.abspath(__file__)); D = os.environ.get('MOTE_TMP', '/tmp/mote-bench'); os.makedirs(D, exist_ok=True)
ALL = 'hello sumdiv mandel collatz primes sieve matmul spectral nbody edit queens life ints median sort words fib'.split()
def data():
    r = random.Random(1)
    if not os.path.exists(D+'/words.txt'):
        open(D+'/edit.txt', 'w').write('\n'.join(''.join(r.choices('acgt', k=20000)) for _ in range(2))+'\n')
        n = [r.randrange(-10**9, 10**9) for _ in range(5_000_000)]; open(D+'/ints.txt', 'w').write('\n'.join(map(str, n))+'\n'); 0
        voc = [''.join(r.choices('etaoinshrdlucmfwypvbgkjqxz', weights=range(26, 0, -1), k=1+int(r.expovariate(.22)))) for _ in range(60000)]
        w = r.choices(voc, weights=[1/(i+3) for i in range(60000)], k=8_000_000); open(D+'/words.txt', 'w').write('\n'.join(' '.join(w[i:i+12]) for i in range(0, len(w), 12))+'\n')
    for q in ('median', 'sort'):
        if not os.path.exists(f'{D}/{q}.txt'): os.symlink('ints.txt', f'{D}/{q}.txt')
def rust(src, out, opt='3', cpu='native'):
    if os.path.exists(out) and os.path.getmtime(out) > os.path.getmtime(src): return
    subprocess.run(['rustc', '--edition', '2024', '-Copt-level='+opt, '-Ctarget-cpu='+cpu, '-Clto=fat', '-Ccodegen-units=1', '-Cpanic=abort', '-Cstrip=symbols', src, '-o', out], check=True, stderr=subprocess.DEVNULL)
def build(n, cpu='native'):
    s = '' if cpu == 'native' else '.'+cpu
    subprocess.run([B+'/../mote', 'build', f'{B}/mote/{n}.mo', '-o', f'{D}/{n}.mote{s}', '--cpu', cpu], check=True); rust(f'{B}/rust/{n}.rs', f'{D}/{n}.rust{s}', cpu=cpu)
    if cpu == 'native':
        rust(f'{B}/rust/{n}.rs', f'{D}/{n}.rustz', 'z')
        t = f'{B}/rust_tuned/{n}.rs'
        if os.path.exists(t): rust(t, f'{D}/{n}.tuned')
def once(exe, n):
    """wall, cpu seconds, peak RSS KiB, output"""
    f = f'{D}/{n}.txt' if os.path.exists(f'{D}/{n}.txt') else '/dev/null'
    r = subprocess.run([D+'/meas', f, exe], capture_output=True); w, c, m, st = map(int, r.stderr.split()[-4:])
    return w/1e9, c/1e6, m, r.stdout.decode().strip() if st == 0 else f'exit {st}'
def measure(exes, n, budget=3.0):
    """interleaved runs A B A B ..., so that clock drift hits all candidates alike"""
    rs = {k: [once(e, n)] for k, e in exes.items()}; k = max(5, min(25, int(budget/max(sum(r[0][0] for r in rs.values()), 1e-3))))
    for _ in range(k-1):
        for q, e in exes.items(): rs[q].append(once(e, n))
    return {q: summary(exes[q], r) for q, r in rs.items()}
def exact_rss(exe, n):
    """resident pages (page table walk) while the program is blocked writing its result; the kernel's peak counter is too coarse for tiny processes"""
    r, w = os.pipe(); os.set_blocking(w, False)
    try:
        while True: os.write(w, b'x'*4096)
    except BlockingIOError: pass
    try:
        while True: os.write(w, b'x')
    except BlockingIOError: pass
    os.set_blocking(w, True); f = f'{D}/{n}.txt'; p = subprocess.Popen([exe], stdin=open(f if os.path.exists(f) else '/dev/null'), stdout=w)
    try:
        while 'pipe' not in open(f'/proc/{p.pid}/wchan').read(): time.sleep(.002)
        return int(re.search(r'^Rss:\s+(\d+)', open(f'/proc/{p.pid}/smaps_rollup').read(), re.M)[1])
    finally: p.kill(); p.wait(); os.close(r); os.close(w)
def summary(exe, r):
    return dict(t=min(x[0] for x in r), med=statistics.median(x[0] for x in r), cpu=min(x[1] for x in r), rss=min(x[2] for x in r), size=os.path.getsize(exe), out=r[0][3], runs=len(r))
if __name__ == '__main__':
    cpu = 'native'; a = sys.argv[1:]
    if '--cpu' in a: i = a.index('--cpu'); cpu = a[i+1]; del a[i:i+2]
    names = a or ALL; data(); subprocess.run(['clang', '-O2', '-nostdlib', '-static', '-fno-builtin', '-fno-stack-protector', B+'/meas.c', '-o', D+'/meas'], check=True); fn = f'{B}/results.{cpu}.json'; s = '' if cpu == 'native' else '.'+cpu
    with ThreadPoolExecutor(4) as ex: list(ex.map(lambda n: build(n, cpu), names))
    res = json.load(open(fn)) if os.path.exists(fn) else {}
    print(f'{"":10}{"rust s":>9}{"mote s":>9}{"x":>7} {"rustKB":>8}{"moteKB":>8} {"rustRSS":>8}{"moteRSS":>8}  tuned')
    for n in names:                                     # strictly one at a time: timings must not disturb each other
        ex = {k: f'{D}/{n}.{k}{s}' for k in ('rust', 'mote')}
        if cpu == 'native' and os.path.exists(f'{B}/rust_tuned/{n}.rs'): ex['tuned'] = f'{D}/{n}.tuned'
        v = measure(ex, n)
        if cpu == 'native':
            v['rustz'] = dict(size=os.path.getsize(f'{D}/{n}.rustz'))
        for k, e in ex.items(): v[k]['rss'] = max(v[k]['rss'], exact_rss(e, n))
        ok = v['rust']['out'] == v['mote']['out'] and ('tuned' not in v or v['tuned']['out'] == v['rust']['out']); res[n] = v; R, M = v['rust'], v['mote']
        print(f'{n:10}{R["t"]:9.4f}{M["t"]:9.4f}{R["t"]/M["t"]:7.1f} {R["size"]/1024:8.1f}{M["size"]/1024:8.1f} {R["rss"]:8}{M["rss"]:8}  {v["tuned"]["t"] if "tuned" in v else 0:.4f}', '' if ok else f'  OUTPUT DIFFERS {R["out"][:60]!r} {M["out"][:60]!r}', flush=True)
    json.dump(res, open(fn, 'w'), indent=1)
