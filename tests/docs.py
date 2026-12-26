"""runs every example of docs/ANLEITUNG.md and compares it with the output shown there (natively and with a collection at every region end)"""
import os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from run import M, CFG, R
T = open(R+'/docs/ANLEITUNG.md').read(); L = re.findall(r'```mote\n(.*?)```\n```(ausgabe|fehler)\n(.*?)```', T, re.S); bad = 0; f = tempfile.mktemp()
assert len(L) == T.count('```mote'), 'example without output'
for src, kind, want in L:
    for c in ('native', 'small', 'stress'):
        try: M.build(src, f, path=R, **CFG[c]); r = subprocess.run([f], capture_output=True, text=True, timeout=20); got = r.stderr if kind == 'fehler' else r.stdout; ok = got.rstrip() == want.rstrip() and r.returncode == (101 if kind == 'fehler' else 0)
        except Exception as e: got, ok = str(e), False
        if not ok: bad += 1; print(f'--- {c}\n{src}--- expected\n{want}--- got\n{got}')
print(f'{3*len(L)-bad}/{3*len(L)} examples correct'); sys.exit(bad > 0)
