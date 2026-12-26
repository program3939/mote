"""runs every example of docs/GUIDE.md and compares it with the output shown there (natively and with a collection at every region end)"""
import os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from run import M, CFG, R
T = open(R+'/docs/GUIDE.md', encoding='utf-8').read(); L = re.findall(r'```mote\n(.*?)```\n```(output|error)\n(.*?)```', T, re.S)
def job(j):
    (src, kind, want), c = j; d = tempfile.mkdtemp()
    try: f = M.build(src, d+'/t', path=R, **CFG[c]); r = subprocess.run([f], capture_output=True, encoding='utf-8', timeout=20, cwd=d); got = r.stderr if kind == 'error' else r.stdout; ok = got.rstrip() == want.rstrip() and r.returncode == (101 if kind == 'error' else 0)
    except Exception as e: got, ok = str(e), False
    return '' if ok else f'--- {c}\n{src}--- expected\n{want}--- got\n{got}'
if __name__ == '__main__':
    from multiprocessing import Pool
    assert len(L) == T.count('```mote'), 'example without output'
    with Pool() as p: bad = [b for b in p.imap(job, [(x, c) for x in L for c in ('native', 'small', 'stress')], 1) if b]
    print(*bad, f'{3*len(L)-len(bad)}/{3*len(L)} examples correct', sep='\n'); sys.exit(bool(bad))
