"""Question 4b: how do compile time and code size grow with program size?  'deep': each function calls the previous one twice.  'wide': many different functions and loops."""
import subprocess, time, os, json, sys
CASES = [tuple([a.split(':')[0], int(a.split(':')[1])]) for a in sys.argv[1:]] or [('deep', 1), ('deep', 4), ('deep', 7), ('deep', 10), ('deep', 13), ('wide', 1), ('wide', 5), ('wide', 20), ('wide', 60)]
A = os.path.dirname(os.path.abspath(__file__)); D = os.environ.get('MOTE_TMP', '/tmp'); LIM = 40
def deep(n):
    m = ['f0(x)=x*3%7+1']; r = ['fn f0(x: i64) -> i64 { (x * 3).rem_euclid(7) + 1 }']
    for k in range(1, n+1): m.append(f'f{k}(x)=f{k-1}(x)+f{k-1}(x+{k})*{k}%1000'); r.append(f'fn f{k}(x: i64) -> i64 {{ f{k-1}(x) + (f{k-1}(x + {k}) * {k}).rem_euclid(1000) }}')
    return '\n'.join(m)+f'\nsum i<100: f{n}(i)\n', '\n'.join(r)+f'\nfn main() {{ println!("{{}}", (0..100).map(f{n}).sum::<i64>()); }}\n'
def wide(n):
    m, r, c = [], [], []
    for k in range(n):
        m.append(f'g{k}(x)=\n s=x\n while s>{k+3}: s=s%2?s//3+{k%5}:s//2\n s*{k+1}'); r.append(f'fn g{k}(x: i64) -> i64 {{ let mut s = x; while s > {k+3} {{ s = if s % 2 != 0 {{ s / 3 + {k%5} }} else {{ s / 2 }}; }} s * {k+1} }}')
        c.append((f'a{k}=[i<{50+k}: g{k}(i*{k+7})]\nt+=sum a{k}', f'let a: Vec<i64> = (0..{50+k}).map(|i| g{k}(i * {k+7})).collect(); t += a.iter().sum::<i64>();'))
    return '\n'.join(m)+'\nt=0\n'+'\n'.join(x[0] for x in c)+'\nt\n', '\n'.join(r)+'\nfn main() { let mut t = 0; '+'\n'.join(x[1] for x in c)+' println!("{t}"); }\n'
def go(cmd):
    t = time.time()
    try: ok = subprocess.run(cmd, capture_output=True, timeout=LIM).returncode == 0
    except subprocess.TimeoutExpired: return None
    return time.time()-t if ok else -1
from concurrent.futures import ThreadPoolExecutor
def case(a):
    kind, n = a; m, r = (deep if kind == 'deep' else wide)(n); f = f'{D}/scale2_{kind}{n}'; open(f+'.mo', 'w').write(m); open(f+'.rs', 'w').write(r); out = []
    for cmd, x in (([A+'/../mote', 'build', f+'.mo', '-o', f+'.m'], f+'.m'), (['rustc', '--edition', '2024', '-Copt-level=3', '-Ctarget-cpu=native', '-Clto=fat', '-Ccodegen-units=1', '-Cpanic=abort', '-Cstrip=symbols', f+'.rs', '-o', f+'.r'], f+'.r')):
        t = go(cmd); out.append((t, os.path.getsize(x) if t and t > 0 else 0, subprocess.run([x], capture_output=True, text=True, timeout=20).stdout.strip() if t and t > 0 else '-'))
    return kind, n, out
if __name__ == '__main__':
    base = None; res = []
    for kind, n, ((tm, sm, om), (tr, sr, o2)) in ThreadPoolExecutor(3).map(case, CASES):
        s = lambda t: '  >40 s' if t is None else '  ERROR' if t < 0 else f'{t:6.1f}s'
        print(f'{kind} {n:4}  compile mote {s(tm)} rust {s(tr)}   size mote {sm/1024:8.1f} KB  rust {sr/1024:7.1f} KB (minus 297 KB std: {sr/1024-297:6.1f})', '' if om == o2 or '-' in (om, o2) else f'DIFF {om} {o2}', flush=True); res.append((kind, n, tm, tr, sm, sr))
    json.dump(res, open(A+'/scale.json', 'w'))
