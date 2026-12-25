"""Question 1: did Rust get every relevant compiler option?  Best of 4 flag sets per task, PGO trained on the very input that is measured."""
import sys, os, subprocess, json, glob, shutil
from concurrent.futures import ThreadPoolExecutor
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A+'/../bench'); import bench; from bench import D, B, ALL, once, summary
BASE = ['rustc', '--edition', '2024', '-Copt-level=3', '-Ctarget-cpu=native', '-Clto=fat', '-Ccodegen-units=1', '-Cpanic=abort', '-Cstrip=symbols']
W5 = ['-Ctarget-feature=-prefer-256-bit']; PD = glob.glob('/root/.rustup/toolchains/*/lib/rustlib/*/bin/llvm-profdata')[0]
def go(cmd, **k): subprocess.run(cmd, check=True, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL, **k)
def build(n):
    s = f'{B}/rust/{n}.rs'; go(BASE+W5+[s, '-o', f'{D}/{n}.f_w512']); p = f'{D}/pgo_{n}'; shutil.rmtree(p, ignore_errors=True)
    go(BASE+[f'-Cprofile-generate={p}', s, '-o', f'{D}/{n}.gen']); f = f'{D}/{n}.txt'; go([f'{D}/{n}.gen'], stdin=open(f if os.path.exists(f) else '/dev/null'))
    go([PD, 'merge', '-o', p+'.prof', p]); go(BASE+[f'-Cprofile-use={p}.prof', s, '-o', f'{D}/{n}.f_pgo']); go(BASE+W5+[f'-Cprofile-use={p}.prof', s, '-o', f'{D}/{n}.f_pgo512'])
if __name__ == '__main__':
    N = [n for n in ALL if n not in ('hello', 'fib')]; list(ThreadPoolExecutor(4).map(build, N)); res = {}
    print(f'{"":10}{"base":>8}{"512bit":>8}{"PGO":>8}{"PGO+512":>8}{"mote":>8}   x(base) x(best)')
    for n in N:
        ex = {'base': f'{D}/{n}.rust', 'w512': f'{D}/{n}.f_w512', 'pgo': f'{D}/{n}.f_pgo', 'pgo512': f'{D}/{n}.f_pgo512', 'mote': f'{D}/{n}.mote'}; r = {k: [] for k in ex}
        for _ in range(3):
            for k, e in ex.items(): r[k].append(once(e, n)[0])
        t = {k: min(v) for k, v in r.items()}; b = min(t[k] for k in t if k != 'mote'); res[n] = t
        print(f'{n:10}'+''.join(f'{t[k]*1e3:8.1f}' for k in ex)+f'{t["base"]/t["mote"]:9.2f}{b/t["mote"]:8.2f}', flush=True)
    json.dump(res, open(A+'/flags.json', 'w'), indent=1)
