"""program size of the 17 old tasks: Mote (default, --small) against Rust without std and libc, same linker settings, section tables stripped (sizes of the Rust side from v1/audit/nostd.py)"""
import json, os, subprocess, math
from concurrent.futures import ThreadPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.environ['MOTE_TMP']; N = json.load(open(R+'/v1/audit/nostd.json')); gm = lambda v: math.exp(sum(map(math.log, v))/len(v))
def one(n):
    r = dict(N[n])
    for k, f in (('m3', []), ('mz', ['--small'])): x = f'{D}/sz.{n}.{k}'; subprocess.run([R+'/mote', 'build', f'{D}/w_{n}.mo', '-o', x]+f, check=True); r[k] = os.path.getsize(x)
    return n, r
res = dict(ThreadPoolExecutor(4).map(one, N)); print(f'{"bytes":10}{"rust std":>9}{"no_std O3":>10}{"lean O3":>9}{"mote":>8} |{"no_std z":>9}{"lean z":>8}{"mote small":>11}')
for n, r in res.items(): print(f'{n:10}{r["std"]:9}{r["nostd3"]:10}{r["lean3"]:9}{r["m3"]:8} |{r["nostdz"]:9}{r["leanz"]:8}{r["mz"]:11}')
V = res.values(); print('Rust/Mote geomean: default', {k: round(gm([r[k]/r['m3'] for r in V]), 2) for k in ('std', 'nostd3', 'lean3')}, 'small', {k: round(gm([r[k]/r['mz'] for r in V]), 2) for k in ('nostdz', 'leanz')}, 'smaller than lean z in', sum(r['mz'] < r['leanz'] for r in V), 'of', len(V))
