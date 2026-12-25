"""turn results.*.json + tokens.json into RESULTS.md"""
import json, os, math
B = os.path.dirname(os.path.abspath(__file__)); L = lambda f: json.load(open(f'{B}/{f}')); N, X, R, T = L('results.native.json'), L('results.x86-64.json'), L('results.riscv.json'), L('tokens.json')
O = 'hello sumdiv mandel collatz primes sieve matmul spectral nbody edit queens life ints median sort words fib'.split()
W = dict(hello='Text ausgeben', sumdiv='Summe mit Teilbarkeitsfilter', mandel='Mandelbrot', collatz='längste Collatz-Kette', primes='Primzahlen per Probedivision', sieve='Sieb bis 10⁸', matmul='Matrixprodukt 1000²', spectral='Spektralnorm', nbody='5-Körper-Simulation', edit='Editierdistanz 20000²', queens='13 Damen (Rekursion)', life='Game of Life 1000², 500 Schritte', ints='5 Mio. Zahlen summieren', median='Median von 5 Mio. Zahlen', sort='5 Mio. Zahlen sortieren', words='Top-10-Wörter aus 8 Mio.', fib='fib(42) rekursiv')
gm = lambda v: math.exp(sum(map(math.log, v))/len(v)); fair = [n for n in O if n not in ('hello', 'fib')]
def f(x): return f'{x:.1f}×' if x < 100 else f'{x:.0f}×'
kb = lambda x: f'{x/1024:.1f}' if x < 10240 else f'{x/1024:.0f}'
o = ['# Messergebnisse', '', 'Erzeugt von `bench/report.py` aus den JSON-Rohdaten. Verhältnis > 1: Mote ist besser.', '', '**Achtung:** Größe und RAM messen hier vor allem die Rust-Standardbibliothek, und der Compiler wurde an diesen Aufgaben optimiert. Einordnung in `AUDIT.md`.', '', '## Zeit, Größe, Speicher (AVX-512-CPU, beide mit `native`)', '', '| Aufgabe | Rust ms | Mote ms | schneller | Rust KB | Mote KB | Rust RAM KB | Mote RAM KB |', '|---|--:|--:|--:|--:|--:|--:|--:|']
for n in O: a, b = N[n]['rust'], N[n]['mote']; o.append(f'| {n}: {W[n]} | {a["t"]*1e3:.1f} | {b["t"]*1e3:.1f} | {f(a["t"]/b["t"])} | {kb(a["size"])} | {kb(b["size"])} | {a["rss"]} | {b["rss"]} |')
sp = lambda D: gm([D[n]['rust']['t']/D[n]['mote']['t'] for n in fair]); ins = gm([R[n]['rust']['insns']/R[n]['mote']['insns'] for n in fair])
sz = gm([N[n]['rust']['size']/N[n]['mote']['size'] for n in O]); szz = gm([N[n]['rustz']['size']/N[n]['mote']['size'] for n in O]); rs = gm([N[n]['rust']['rss']/N[n]['mote']['rss'] for n in O])
o += ['', f'Geometrisches Mittel ohne `hello` und `fib`: **{sp(N):.1f}× schneller**. Dateigröße {sz:.0f}× kleiner ({szz:.0f}× gegenüber Rust mit `opt-level=z`). Arbeitsspeicher {rs:.0f}× kleiner.', '', '## Schwächere Hardware', '', '| Aufgabe | x86-64 von 2003 (nur SSE2), Zeit | RISC-V ohne SIMD, Instruktionen |', '|---|--:|--:|']
for n in O: o.append(f'| {n} | {f(X[n]["rust"]["t"]/X[n]["mote"]["t"])} | {f(R[n]["rust"]["insns"]/R[n]["mote"]["insns"])} |')
o += [f'| **Mittel (ohne hello, fib)** | **{sp(X):.1f}×** | **{ins:.1f}×** |', '', '## Tokens (o200k-Tokenizer)', '', '| Aufgabe | Mote | Rust | Rust ohne Leerraum | Rust/Mote |', '|---|--:|--:|--:|--:|']
for n in O: t = {k: v['o200k'] for k, v in T[n].items()}; o.append(f'| {n} | {t["mote"]} | {t["rust"]} | {t["mini"]} | {f(t["rust"]/t["mote"])} |')
o += ['', '| Tokenizer | Rust/Mote (Mittel) | gegen Rust ohne Leerraum | Summe aller Programme |', '|---|--:|--:|--:|']
for k in ('o200k', 'cl100k', 'claude2', 'llama3', 'mistral'): o.append(f'| {k} | {gm([T[n]["rust"][k]/T[n]["mote"][k] for n in O]):.1f}× | {gm([T[n]["mini"][k]/T[n]["mote"][k] for n in O]):.1f}× | {sum(T[n]["rust"][k] for n in O)/sum(T[n]["mote"][k] for n in O):.1f}× |')
o += ['', '## Gegen von Hand optimiertes Rust', '', 'AVX-512-Intrinsics, eigener Hasher, bei `edit` ein besserer Algorithmus (Myers, bitparallel).', '', '| Aufgabe | Mote ms | Rust optimiert ms | Mote schneller | Tokens Mote | Tokens Rust optimiert |', '|---|--:|--:|--:|--:|--:|']
tn = [n for n in O if 'tuned' in N[n]]
for n in tn: o.append(f'| {n} | {N[n]["mote"]["t"]*1e3:.1f} | {N[n]["tuned"]["t"]*1e3:.1f} | {N[n]["tuned"]["t"]/N[n]["mote"]["t"]:.2f}× | {T[n]["mote"]["o200k"]} | {T[n]["tuned"]["o200k"]} |')
o += ['', f'Mittel: {gm([N[n]["tuned"]["t"]/N[n]["mote"]["t"] for n in tn]):.2f}× bei {gm([T[n]["tuned"]["o200k"]/T[n]["mote"]["o200k"] for n in tn]):.0f}× mehr Tokens auf Rust-Seite.', '']
bad = [n for n in O if not N[n]['rust']['out'] == N[n]['mote']['out'] or not X[n]['rust']['out'] == X[n]['mote']['out'] or not R[n]['rust']['out'] == R[n]['mote']['out']]
o += [f'Ausgaben auf allen drei Plattformen identisch: {"ja" if not bad else "NEIN " + str(bad)}.', '']; open(B+'/../RESULTS.md', 'w').write('\n'.join(o)); print('\n'.join(o))
