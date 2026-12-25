"""Weak hardware: RV64GC without any SIMD, executed instructions counted by a QEMU plugin (exact and reproducible).
Problem sizes are scaled down identically in both languages.  usage: riscv.py <qemu-riscv64> <plugin.so>"""
import subprocess, os, sys, json, re
from concurrent.futures import ThreadPoolExecutor
B = os.path.dirname(os.path.abspath(__file__)); D = os.environ.get('MOTE_TMP', '/tmp/mote-bench'); Q, P = sys.argv[1:3]
SC = {'hello': [], 'sumdiv': [('1e9', '1e7'), ('1_000_000_000', '10_000_000')], 'mandel': [('n=2000', 'n=200'), ('n = 2000', 'n = 200')], 'collatz': [('3e6', '3e4'), ('3_000_000', '30_000')], 'primes': [('5e6', '1e5'), ('5_000_000', '100_000')],
 'sieve': [('1e8', '3e6'), ('100_000_000', '3_000_000')], 'matmul': [('n=1000', 'n=128'), ('n = 1000', 'n = 128')], 'spectral': [('n=2000', 'n=200'), ('n = 2000', 'n = 200')], 'nbody': [('5e6', '5e4'), ('5_000_000', '50_000')], 'edit': [], 'queens': [('2**13', '2**9'), ('1 << 13', '1 << 9')],
 'life': [('n=1000', 'n=200'), ('t<500', 't<50'), ('n = 1000', 'n = 200'), ('0..500', '0..50')], 'ints': [], 'median': [], 'sort': [], 'words': [], 'fib': [('f(42)', 'f(25)'), ('fib(42)', 'fib(25)')]}
CUT = {'edit': None, 'ints': 200_000, 'median': 200_000, 'sort': 200_000, 'words': 20_000}
def one(n):
    r = {}
    for l, e in (('mote', 'mo'), ('rust', 'rs')):
        s = open(f'{B}/{l}/{n}.{e}').read()
        for a, b in SC[n]: s = s.replace(a, b)
        f = f'{D}/{n}.rv.{e}'; x = f'{D}/{n}.{l}.rv'; open(f, 'w').write(s)
        c = [B+'/../mote', 'build', f, '-o', x, '--target', 'riscv64-unknown-linux-gnu', '--cpu', 'rv64gc'] if l == 'mote' else ['rustc', '--crate-name', 'x', '--edition', '2024', '--target', 'riscv64gc-unknown-linux-musl', '-Copt-level=3', '-Clto=fat', '-Ccodegen-units=1', '-Cpanic=abort', '-Cstrip=symbols', '-Clinker=rust-lld', '-Ctarget-feature=+crt-static', '-Clink-self-contained=yes', f, '-o', x]
        subprocess.run(c, check=True, stderr=subprocess.DEVNULL if l == 'rust' else None)
        inp = '/dev/null'
        if n in CUT:
            inp = f'{D}/{n}.rv.txt'; t = open(f'{D}/{n}.txt').read().split('\n'); open(inp, 'w').write('\n'.join(q[:1500] for q in t)+'\n' if n == 'edit' else '\n'.join(t[:CUT[n]])+'\n')
        p = subprocess.run([Q, '-plugin', P, x], stdin=open(inp), capture_output=True, text=True, timeout=120); r[l] = dict(insns=int(p.stderr.split()[-1]) if p.returncode == 0 else 0, size=os.path.getsize(x), out=p.stdout.strip() if p.returncode == 0 else f'exit {p.returncode} {p.stderr[-200:]}')
    return n, r
if __name__ == '__main__':
    names = sys.argv[3:] or list(SC); fn = B+'/results.riscv.json'; res = json.load(open(fn)) if os.path.exists(fn) else {}
    print(f'{"":10}{"rust Minsn":>12}{"mote Minsn":>12}{"x":>7}{"rustKB":>9}{"moteKB":>8}')
    for n, r in ThreadPoolExecutor(4).map(one, names):      # instruction counts do not depend on machine load
        a, b = r['rust'], r['mote']; res[n] = r
        print(f'{n:10}{a["insns"]/1e6:12.3f}{b["insns"]/1e6:12.3f}{a["insns"]/max(b["insns"], 1):7.1f}{a["size"]/1024:9.1f}{b["size"]/1024:8.1f}', '' if a['out'] == b['out'] else f'DIFF {a["out"][:200]!r} {b["out"][:200]!r}')
    json.dump(res, open(fn, 'w'), indent=1)
