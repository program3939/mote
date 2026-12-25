"""development tasks against the reference outputs of the collection, normally, optimised for size, and with a collection at every region end"""
import os, sys, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R+'/tests'); from run import M, CFG
P = os.environ['PLB']+'/bench/algorithm'
T = [('nsieve', 'nsieve', '4', '4_out'), ('binarytrees', 'binarytrees', '10', '10_out'), ('merkletrees', 'merkletrees', '10', '10_out'), ('fasta', 'fasta', '1000', '1000_out'), ('knucleotide', 'knucleotide', '25000_in', '25000_out'), ('lru', 'lru', '10 1000', '10_1000_out'), ('lru', 'lru', '100 10000', '100_10000_out'),
     ('fannkuch', 'fannkuch-redux', '7', '7_out'), ('mandelbrot', 'mandelbrot', '200', '200_out'), ('pidigits', 'pidigits', '30', '30_out'), ('edigits', 'edigits', '1000', '1000_out'), ('jsonserde', 'json-serde', 'sample 10', 'sample_10_out'), ('spectral', 'spectral-norm', '100', '100_out'), ('nbody', 'nbody', '1000', '1000_out'), ('hello', 'helloworld', 'QwQ', 'QwQ_out')]
def job(a):
    (n, d, arg, out), c = a; f = tempfile.mktemp()
    try: M.build(open(f'{R}/dev/{n}.mo').read(), f, path=R+'/dev', **CFG[c]); r = subprocess.run([f]+arg.split(), cwd=f'{P}/{d}', capture_output=True, timeout=20).stdout
    except Exception as e: r = str(e)[:200].encode()
    w = open(f'{P}/{d}/{out}', 'rb').read(); return n, c, r.strip() == w.strip(), r[:80]
if __name__ == '__main__':
    bad = 0
    for n, c, ok, r in ThreadPoolExecutor(4).map(job, [(t, c) for t in T for c in ('native', 'small', 'stress')]):
        if not ok: bad += 1; print('FAIL', n, c, r)
    print(f'{3*len(T)-bad}/{3*len(T)} reference outputs reproduced')
