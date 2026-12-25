"""development tasks: Mote 2 against the fastest simple Rust program of the collection (single threaded, no hand written SIMD)"""
import os, sys, subprocess, json, math
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.environ['MOTE_TMP']+'/d2'; os.makedirs(D+'/src/bin', exist_ok=True); P = os.environ['PLB']+'/bench/algorithm'
T = {'nsieve': ('nsieve', '1', '12'), 'binarytrees': ('binarytrees', '3', '18'), 'merkletrees': ('merkletrees', '1', '17'), 'nbody': ('nbody', '1', '5000000'), 'spectral': ('spectral-norm', '2', '4000'), 'fasta': ('fasta', '1c', '2500000'), 'knucleotide': ('knucleotide', '8', P+'/knucleotide/2500000_in'),
     'fannkuch': ('fannkuch-redux', '1', '10'), 'mandelbrot': ('mandelbrot', '8', '1000'), 'pidigits': ('pidigits', '1', '4000'), 'edigits': ('edigits', '1', '100000'), 'lru': ('lru', '1', '1000 1000000')}
def once(exe, a): r = subprocess.run(['timeout', '20', D+'/meas', '/dev/null', exe]+a, capture_output=True); r.stderr = r.stderr if r.returncode == 0 else b'99000000000 0 0 9'; w, c, m, st = map(int, r.stderr.split()[-4:]); return w/1e6, m, r.stdout if st == 0 else b'exit %d' % st
if __name__ == '__main__':
    s = open(R+'/v1/bench/meas.c').read().replace('char *a[] = {av[2], 0};', 'char **a = av + 2;'); open(D+'/m.c', 'w').write(s); subprocess.run(['clang', '-O2', '-nostdlib', '-static', '-fno-builtin', '-fno-stack-protector', D+'/m.c', '-o', D+'/meas'], check=True)
    if not os.path.exists(D+'/target') or '--rust' in sys.argv:
        open(D+'/Cargo.toml', 'w').write('[package]\nname="h"\nversion="0.1.0"\nedition="2021"\n[workspace]\n[dependencies]\n'+''.join(f'{c}="*"\n' for c in ('bitvec', 'generic-array', 'hashbrown', 'numeric-array', 'md5', 'num-bigint', 'ibig', 'anyhow'))+'[profile.release]\nlto="fat"\ncodegen-units=1\npanic="abort"\nopt-level=3\nstrip=true\n')
        for n, (d, v, _) in T.items(): open(f'{D}/src/bin/{n}.rs', 'w').write(open(f'{P}/{d}/{v}.rs').read())
        r = subprocess.run(['cargo', 'build', '--release', '--keep-going'], cwd=D, env=dict(os.environ, RUSTFLAGS='-Ctarget-cpu=native'), capture_output=True, text=True); print('\n'.join(l for l in r.stderr.split('\n') if l.startswith('error'))[:1500])
    names = [a for a in sys.argv[1:] if a[0] != '-'] or list(T); q = []
    print(f'{"":12}{"rust ms":>9}{"mote ms":>9}{"x":>7}{"rustKB":>8}{"moteKB":>7}{"rust RSS":>10}{"mote RSS":>9}')
    from concurrent.futures import ThreadPoolExecutor
    list(ThreadPoolExecutor(4).map(lambda n: subprocess.run([R+'/mote', 'build', f'{R}/dev/{n}.mo', '-o', f'{D}/{n}.mote']), names))
    for n in names:
        a = T[n][2].split(); A, B = f'{D}/target/release/{n}', f'{D}/{n}.mote'
        if not os.path.exists(A): print(n, 'no rust'); continue
        x, y = [], []
        for _ in range(3): x.append(once(A, a)); y.append(once(B, a))
        r, m = min(i[0] for i in x), min(i[0] for i in y); q.append(r/m)
        print(f'{n:12}{r:9.1f}{m:9.1f}{r/m:7.2f}{os.path.getsize(A)/1024:8.0f}{os.path.getsize(B)/1024:7.1f}{min(i[1] for i in x):10}{min(i[1] for i in y):9}', '' if x[0][2].strip() == y[0][2].strip() else f'  DIFF {x[0][2][:60]} {y[0][2][:60]}', flush=True)
    print('geomean %.2f' % math.exp(sum(map(math.log, q))/len(q)))
