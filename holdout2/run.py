"""second round of test tasks (PROTOCOL.md): Mote against the unchanged foreign Rust programs.  run.py label n tasks.."""
import os, sys, json, math, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R+'/holdout'); import run as H1; import subprocess
S = os.environ['MOTE_TMP']; H = S+'/hold2'; I = open(H+'/languages/levenshtein/input.txt').read().split()
T = {'hello': [], 'loops': ['40'], 'fibonacci': ['40'], 'levenshtein': I, 'treap': [], 'munchausen': [], 'fib47': [], 'leibniz': []}
num = lambda b: [round(float(x), 9) for x in re.findall(rb'-?\d+\.?\d*', b)]
if __name__ == '__main__':
    label, n = sys.argv[1], int(sys.argv[2]); f = f'{R}/holdout2/{label}.json'; res = json.load(open(f)) if os.path.exists(f) else {}
    for t in sys.argv[3:] or T:
        E, F = f'{S}/h2.{t}', f'{S}/h2.{t}.rust'; subprocess.run([R+'/mote', 'build', f'{R}/holdout2/{t}.mo', '-o', E], check=True); subprocess.run([R+'/mote', 'build', f'{R}/holdout2/{t}.mo', '--small', '-o', E+'.small'], check=True)
        x, y = [], []; w = H+'/speed-comparison/src' if t == 'leibniz' else None; a = ['rounds.txt'] if t == 'leibniz' else T[t]
        for _ in range(n): x.append(H1.once(F, T[t], w)); y.append(H1.once(E, a, w))
        if any(q[2] for q in x+y): print(f'{t} FAILED {[q[2] for q in x+y]}'); continue
        r, m = min(q[0] for q in x), min(q[0] for q in y); g = lambda v: sorted(v)[len(v)//2]; same = x[0][3].split() == y[0][3].split() or num(x[0][3]) == num(y[0][3])
        res[t] = dict(rust=r, mote=m, noise=[max(q[0] for q in x)/r, max(q[0] for q in y)/m], rss=[g([q[1] for q in x]), g([q[1] for q in y])], size=[os.path.getsize(F), os.path.getsize(E), os.path.getsize(E+'.small')], same=same)
        print(f'{t:11} rust {r:8.1f} ms  mote {m:8.1f} ms  {r/m:6.2f}x  noise {res[t]["noise"][0]:.2f}/{res[t]["noise"][1]:.2f}  RSS {res[t]["rss"]} KB  size {res[t]["size"]}  {"ok" if same else "see "+str((x[0][3][:40], y[0][3][:40]))}', flush=True); json.dump(res, open(f, 'w'), indent=1)
    if len(res) == len(T): V = sorted(v['rust']/v['mote'] for v in res.values()); print(f'speed geomean {math.exp(sum(map(math.log, V))/len(V)):.2f} median {(V[3]+V[4])/2:.2f} range {V[0]:.2f}..{V[-1]:.2f}  size {math.exp(sum(math.log(v["size"][0]/v["size"][1]) for v in res.values())/len(V)):.0f}x')
