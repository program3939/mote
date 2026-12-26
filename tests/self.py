"""the compiler in Mote (self/) against the one in Python: it compiles itself three times with the same result, and both write the same LLVM IR
usage: self.py [random programs of each kind], self.py -g compares only the generations"""
import copy, glob, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
os.environ.pop('MOTE', None); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fuzz, heapfuzz; from run import M, R, T
X = '.exe'*(os.name == 'nt'); D = tempfile.mkdtemp(); CF = {'native': [], 'small': ['--small'], 'sse2': ['--cpu', 'x86-64']}
def norm(t):
    """names contain the addresses of objects in one compiler and running numbers in the other, large constants have a sign in one"""
    def f(t): x = {}; return re.sub(r'(%x\.[a-z]+\.|%ta\d\.)(\d+)', lambda m: f'{m[1]}#{x.setdefault(m[2], len(x))}', t)
    x = {}; t = re.sub(r'\b(e|i|src|bnd)\.(\d+)\b', lambda m: x.setdefault(m[0], f'{m[1]}#{len(x)}'), '\ndefine '.join(map(f, t.split('\ndefine ')))); return re.sub(r'\b(1[0-9]{19})\b', lambda m: str(int(m[1])-(1 << 64)), t)
def home(n):
    h = f'{D}/{n}'; os.mkdir(h); shutil.copy(R+'/rt.c', h); shutil.copytree(R+'/lib', h+'/lib'); return h+'/mote'
def ir(src, c, path):
    a = CF[c]; o = copy.copy(M.target(a[1] if len(a) > 1 else 'native', None)); o.small, o.check = '--small' in a, False
    try: return M.compile_ir(src, o, path).run()
    except M.Err as e: return f'mote: {e}'
def one(j):
    n, name, src, path, c, want = j; f = f'{path}/zz{n}.mo'; o = f'{D}/{n}'; open(f, 'w', encoding='utf-8', newline='\n').write(src)
    try: r = subprocess.run([A, 'build', f, '-o', o, '--ir', o+'.ll', *CF[c]], capture_output=True, encoding='utf-8', errors='replace')
    finally: os.unlink(f)
    got = open(o+'.ll', encoding='utf-8', errors='replace', newline='').read() if os.path.exists(o+'.ll') else r.stderr.strip()
    for x in (o+'.ll', o+X):
        if os.path.exists(x): os.unlink(x)
    if norm(want) == norm(got): return 0
    print('DIFFERENT', name, c, got[:200] if got.startswith('mote:') else ''); return 1
if __name__ == '__main__':
    S = D+'/self'; shutil.copytree(R+'/self', S); A = home('a')+X; M.build(M.source(S+'/mote.mo'), A, path=S); B = [A]
    for n in 'bc': e = home(n)+X; subprocess.run([B[-1], 'build', S+'/mote.mo', '-o', e], check=True); B.append(e)
    b = [open(e, 'rb').read() for e in B]; bad = b[0] != b[1] or b[1] != b[2]; print('three generations', 'DIFFERENT' if bad else f'identical, {len(b[0])} bytes', flush=True)
    if '-g' in sys.argv: sys.exit(bad)                                          # only the generations
    G = [(f'run.py {i}', x[0], D) for i, x in enumerate(T)]+[(os.path.basename(f), M.source(f), D) for f in glob.glob(R+'/tests/prog/*.mo')+glob.glob(R+'/dev/pairs/*.mo')]
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 0; G += [(f'fuzz {i}', fuzz.program(i)[0], D) for i in range(n)]+[(f'heapfuzz {i}', heapfuzz.G(i).program()[0], D) for i in range(n)]
    for f in glob.glob(R+'/lib/*.mo'): shutil.copy(f, D)
    J = [(f'{c}{i}', *g, c, ir(g[1], c, D)) for c in CF for i, g in enumerate(G)]; e = sum(ThreadPoolExecutor(6).map(one, J)); print(f'{len(J)-e}/{len(J)} programs with the same IR'); sys.exit(bool(bad or e))
