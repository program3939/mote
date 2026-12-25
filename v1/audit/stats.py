"""Question 5: how solid are the averages?  Recomputes them from the raw data, with other means, resampling and leave-one-out."""
import json, math, random, os
A = os.path.dirname(os.path.abspath(__file__)); L = lambda f: json.load(open(f'{A}/{f}')); N = L('../bench/results.native.json'); X = L('expert.json'); H = L('holdout.json'); gm = lambda v: math.exp(sum(map(math.log, v))/len(v)); med = lambda v: sorted(v)[len(v)//2]
T = [n for n in N if n not in ('hello', 'fib')]; r = {n: N[n]['rust']['t']/N[n]['mote']['t'] for n in T}; v = list(r.values()); rnd = random.Random(1)
def ci(v): s = sorted(gm(rnd.choices(v, k=len(v))) for _ in range(20000)); return f'{s[500]:.2f} .. {s[19500]:.2f}'
print(f'published: geometric mean over {len(T)} tasks {gm(v):.2f}  (fastest of {min(N[n]["mote"]["runs"] for n in T)}-{max(N[n]["mote"]["runs"] for n in T)} runs each)'); print('  same with median run instead of fastest  %.2f' % gm([N[n]['rust']['med']/N[n]['mote']['med'] for n in T]))
print('  median task %.2f   total time ratio %.2f   95%% bootstrap over tasks %s' % (med(v), sum(N[n]['rust']['t'] for n in T)/sum(N[n]['mote']['t'] for n in T), ci(v)))
lo = {n: gm([r[m] for m in T if m != n]) for n in T}; print('  leave one out: %.2f .. %.2f (without %s)' % (min(lo.values()), max(lo.values()), min(lo, key=lo.get)))
print('  including hello and fib it would have been %.1f' % gm(v+[N[n]['rust']['t']/N[n]['mote']['t'] for n in ('hello', 'fib')]))
x = {n: X[n]['t']['idio']/X[n]['t']['mote'] for n in T}; print('repeat measurement (other day time) %.2f, largest change %s' % (gm(list(x.values())), max(((n, round(r[n], 1), round(x[n], 1)) for n in T), key=lambda q: abs(math.log(q[1]/q[2])))))
b = [X[n]['best']/X[n]['t']['mote'] for n in T]; print('best Rust %.2f  95%% %s' % (gm(b), ci(b)))
h = {t: q['t'][q['simple']]/q['t']['mote'] for t, q in H.items()}; hf = {t: q['t'][q['best']]/q['t']['mote'] for t, q in H.items()}; h['lru'] = hf['lru'] = 32.0/32.8     # same data structure on both sides, see expert/lru_tables.rs
print('holdout, equal data structures: simple Rust %.2f (95%% %s)   fastest Rust %.2f' % (gm(list(h.values())), ci(list(h.values())), gm(list(hf.values()))), {k: round(q, 2) for k, q in h.items()})
noise = [max(X[n]['raw']['mote'])/min(X[n]['raw']['mote']) for n in T]; print('spread between runs of the same program: median %.0f%%, worst %.0f%%' % ((med(noise)-1)*100, (max(noise)-1)*100))
