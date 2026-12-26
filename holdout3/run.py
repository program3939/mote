"""third round of test tasks (PROTOCOL.md).  LangArena tasks measure their own inner time like the original suite (preparation and warm-up excluded) and are checked against the official checksums.  run.py label n tasks.."""
import os, sys, json, math, re, subprocess
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); S = os.environ['MOTE_TMP']; L = S+'/hold3/LangArena'; M = S+'/d2/meas'; Q = {x['name']: x for x in json.load(open(L+'/run.js'))}
T = {'tree_arena': 'Binarytrees::Arena', 'bf_rec': 'Brainfuck::Recursion', 'neural': 'Etc::NeuralNet', 'astar': 'Graph::AStar', 'template': 'Template::Regex', 'mazebfs': 'Maze::BFS', 'huffdec': 'Compress::HuffDecode', 'crc32': 'Hash::CRC32', 'jsongen': 'Json::Generate', 'tree_obj': 'Binarytrees::Obj', 'matmul16': 'Matmul::T16', 'sortself': 'Sort::Self', 'lzwdec': 'Compress::LZWDecode', 'calcast': 'Calculator::Ast', 'bwtenc': 'Compress::BWTEncode', 'calcint': 'Calculator::Interpreter', 'fqcnt': None}
def meas(cmd, inp='/dev/null', cwd=None):
    r = subprocess.run(['timeout', '100', M, inp]+cmd, capture_output=True, cwd=cwd); e = r.stderr.split(); w, c, m, st = map(int, e[-4:]) if r.returncode == 0 and len(e) >= 4 else (0, 0, 0, 1); return w/1e6, m, st, r.stdout.decode()
def rust(t):
    if t == 'fqcnt': w, m, st, o = meas([S+'/hold3/biofast/target/release/fqcnt_rustbio', S+'/reads.fq']); return w, m, o.split()
    w, m, st, o = meas([L+'/rust/target/max-perf/benchmarks', L+'/run.js', T[t]]); x = re.search(re.escape(T[t])+r': OK in ([\d.]+)s', o); return float(x[1])*1e3, m, 'OK'
def mote(t):
    w, m, st, o = meas([f'{S}/h3.{t}'], S+'/reads.fq' if t == 'fqcnt' else '/dev/null')
    if st: return None, m, 'exit %d' % st
    if t == 'fqcnt': return w, m, o.split()
    a = o.split(); return float(a[1])*1e3, m, 'OK' if int(a[0]) == Q[T[t]]['checksum'] else 'WRONG '+a[0]
if __name__ == '__main__':
    label, n = sys.argv[1], int(sys.argv[2]); f = f'{R}/holdout3/{label}.json'; res = json.load(open(f)) if os.path.exists(f) else {}; F = L+'/rust/target/max-perf/benchmarks'
    for t in sys.argv[3:] or T:
        subprocess.run([R+'/mote', 'build', f'{R}/holdout3/{t}.mo', '-o', f'{S}/h3.{t}'], check=True); x, y = [], []
        for _ in range(n): x.append(rust(t)); y.append(mote(t))
        if any(q[0] is None or str(q[2]).startswith('WRONG') for q in y) or t == 'fqcnt' and x[0][2] != y[0][2]: print(f'{t:11} FAILED {y[0][2]}'); res[t] = None; json.dump(res, open(f, 'w'), indent=1); continue
        r, m = min(q[0] for q in x), min(q[0] for q in y); res[t] = dict(rust=r, mote=m, noise=[max(q[0] for q in x)/r, max(q[0] for q in y)/m], rss=[min(q[1] for q in x), min(q[1] for q in y)], size=os.path.getsize(f'{S}/h3.{t}'))
        print(f'{t:11} rust {r:8.1f}  mote {m:8.1f}  {r/m:6.2f}x  noise {res[t]["noise"][0]:.2f}/{res[t]["noise"][1]:.2f}  RSS {res[t]["rss"]} KB  size {res[t]["size"]}', flush=True); json.dump(res, open(f, 'w'), indent=1)
    V = sorted(v['rust']/v['mote'] for v in res.values() if v); print(f'{len(V)} of {len(res)} correct, geomean {math.exp(sum(map(math.log, V))/len(V)):.2f} median {V[len(V)//2] if len(V)%2 else (V[len(V)//2]+V[len(V)//2-1])/2:.2f} faster in {sum(v > 1 for v in V)}')
