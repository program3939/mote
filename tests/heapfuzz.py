"""random programs building, changing and sharing nested lists, structs, maps and strings inside loops and functions:
generated as Mote and as Python at the same time; Mote runs normally, optimised for size, and with a collection at every region end"""
import random, subprocess, sys, os, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from run import M, CFG
# types: i int, s string, li ls lli lls lists, mi map string->int, ml map int->list of int, r struct(k int, t string, l list of int, n next)
class G:
    def __init__(s, seed): s.r = random.Random(seed); s.m, s.p, s.n = [], [], 0; s.sc = [{}]; s.fn = []; s.depth = 0
    def out(s, m, p=None): i = ' '*s.depth; s.m += [i+x for x in m.split('\n')]; s.p += [i+x for x in (p or m).split('\n')]
    def new(s, t): s.n += 1; v = f'{t[0]}{s.n}'; return v
    def vars(s, t): return [v for c in s.sc for v, x in c.items() if x == t]
    def pick(s, t):
        v = s.vars(t); return s.r.choice(v) if v else None
    def ex(s, t, d=2):
        """(mote, python) expression of type t"""
        r = s.r; v = s.pick(t)
        if v and (d <= 0 or r.random() < .35): return v, v
        if t == 'i':
            c = r.randrange(8); L = s.pick('li'); S = s.pick('s'); K = s.pick('r'); MI = s.pick('mi'); LL = s.pick('lli')
            if c == 0 and L: return f'len {L}', f'len({L})'
            if c == 1 and L: return f'(sum {L})', f'sum({L})'
            if c == 2 and S: return f'len {S}', f'len({S})'
            if c == 3 and K: return f'{K}.k', f'{K}.k'
            if c == 4 and MI: a, b = s.ex('s', 0); return f'{MI}[{a}]', f'{MI}.get({b},0)'
            if c == 5 and LL: return f'(sum q in {LL}: len q)', f'sum(len(q) for q in {LL})'
            if c == 6 and d > 0: a, b = s.ex('i', d-1), s.ex('i', d-1); o = r.choice('+-*'); return f'(({a[0]}{o}{b[0]})%1009)', f'(({a[1]}{o}{b[1]})%1009)'
            V = s.pick('v'); LV = s.pick('lv')
            if V and r.random() < .3: return f'{V}.a', f'{V}.a'
            if LV and r.random() < .3: return f'(sum q in {LV}: q.a+len q.b)', f'sum(q.a+len(q.b) for q in {LV})'
            x = str(r.randrange(100)); return x, x
        if t == 's':
            c = r.randrange(6); K = s.pick('r'); LS = s.pick('ls')
            if d > 0:
                if c == 0: a, b = s.ex('s', d-1), s.ex('s', d-1); return f'({a[0]}+{b[0]})[:40]', f'({a[1]}+{b[1]})[:40]'
                if c == 1: a, b = s.ex('i', 0); return f'(str {a})', f'str({b})'
                if c == 2: a, b = s.ex('s', 0); return f'{a}[1:4]', f'{b}[1:4]'
                if c == 3 and K: return f'{K}.t', f'{K}.t'
                if c == 4 and LS: return f'{LS}[:3].join("-")', f'"-".join({LS}[:3])'
            x = '"%s"' % ''.join(r.choice('abcxyz') for _ in range(r.randrange(1, 9))); return x, x
        if t in ('li', 'ls'):
            e = t[1]; c = r.randrange(6); LL = s.pick('l'+t); K = s.pick('r') if e == 'i' else None
            if c == 0 and v: return f'{v}[1:]', f'{v}[1:]'
            if c == 1 and v: return f'copy {v}', f'{v}[:]'
            if c == 2 and v: a, b = s.ex(e, 0); return f'{v}[:4]+[{a}]', f'{v}[:4]+[{b}]'
            if c == 3 and v: return f'[z in {v}: z][:9]', f'[z for z in {v}][:9]'
            if c == 4 and K: return f'{K}.l', f'{K}.l'
            q = [s.ex(e, d-1) for _ in range(r.randrange(1, 4))]; return '['+','.join(x[0] for x in q)+']', '['+','.join(x[1] for x in q)+']'
        if t in ('lli', 'lls'):
            q = [s.ex(t[1:], d-1) for _ in range(r.randrange(1, 4))]; return '['+','.join(x[0] for x in q)+']', '['+','.join(x[1] for x in q)+']'
        if t == 'v': a, b = s.ex('i', d-1), s.ex('s', d-1); return f'V({a[0]},{b[0]})', f'V({a[1]},{b[1]})'
        if t == 'lv': q = [s.ex('v', d-1) for _ in range(r.randrange(1, 3))]; return '['+','.join(x[0] for x in q)+']', '['+','.join(x[1] for x in q)+']'
        if t == 'lr': q = [s.ex('r', d-1) for _ in range(r.randrange(1, 3))]; return '['+','.join(x[0] for x in q)+']', '['+','.join(x[1] for x in q)+']'
        if t == 'r':
            a, b, c = s.ex('i', d-1), s.ex('s', d-1), s.ex('li', d-1); n = (v, v) if v and s.r.random() < .5 else ('nil', 'None'); return f'R({a[0]},{b[0]},{c[0]},{n[0]})', f'R({a[1]},{b[1]},{c[1]},{n[1]})'
    def stmt(s, d):
        r = s.r; c = r.randrange(19); T = ['i', 's', 'li', 'ls', 'lli', 'lls', 'r', 'lr', 'v', 'lv']
        if c < 4: t = r.choice(T); e = s.ex(t); v = s.new(t); s.out(f'{v}={e[0]}', f'{v}={e[1]}'); s.sc[-1][v] = t; return
        if c == 4:
            t = r.choice(T); v = s.pick(t)
            if v: e = s.ex(t); s.out(f'{v}={e[0]}', f'{v}={e[1]}')
        elif c in (5, 6):
            t = r.choice(['li', 'ls', 'lli', 'lls', 'lr', 'lv']); v = s.pick(t)
            if v: e = s.ex(t[1:]); s.out(f'if len {v}<30: {v}.push({e[0]})', f'if len({v})<30: {v}.append({e[1]})')
        elif c == 7:
            t = r.choice(['li', 'ls', 'lli', 'lls', 'lr', 'lv']); v = s.pick(t)
            if v: e = s.ex(t[1:]), s.ex(t[1:]); s.out(f'if len {v}<30: {v}+=[{e[0][0]},{e[1][0]}]', f'if len({v})<30: {v}.extend([{e[0][1]},{e[1][1]}])')
        elif c == 8:
            t = r.choice(['li', 'ls', 'lli', 'lr', 'lv']); v = s.pick(t)
            if v: e = s.ex(t[1:]); k = r.randrange(3); s.out(f'if len {v}>{k}: {v}[{k}]={e[0]}', f'if len({v})>{k}: {v}[{k}]={e[1]}')
        elif c == 9:
            v = s.pick('r')
            if v: f, t = r.choice([('k', 'i'), ('t', 's'), ('l', 'li')]); e = s.ex(t); s.out(f'{v}.{f}={e[0]}', f'{v}.{f}={e[1]}')
        elif c == 10:
            v = s.pick('mi')
            if v: a, b = s.ex('s'), s.ex('i'); s.out(f'{v}[{a[0]}]+={b[0]}', f'{v}[{a[1]}]={v}.get({a[1]},0)+{b[1]}')
        elif c == 11:
            v = s.pick('ml')
            if v: a, b = s.ex('i'), s.ex('i'); s.out(f'{v}[{a[0]}%7].push({b[0]})', f'{v}.setdefault({a[1]}%7,[]).append({b[1]})')
        elif c == 12:
            v = s.pick('ls') or s.pick('li')
            if v: s.out(f'if len {v}>1: _=pop {v}', f'if len({v})>1: {v}.pop()')
        elif c in (17, 18):                                             # large containers that grow, die and leave their buffers to others
            t = r.choice(['r', 'ml', 'mi', 'll']); K = r.randrange(40, 900); i = s.new('p'); v = s.pick(t); a, b = s.ex('i', 0)
            if t == 'll':
                v, w = s.new('ls'), s.new('i'); s.out(f'{v}=[]\n{w}=0\nfor {i}<{K}:\n {v}.push("{{{i}*3}}x")\n {w}+=len {v}[-1]\n{v}={v}[-2:]', f'{v}=[]\n{w}=0\nfor {i} in range({K}):\n {v}.append(f"{{{i}*3}}x")\n {w}+=len({v}[-1])\n{v}={v}[-2:]'); s.sc[-1][v] = 'ls'; s.sc[-1][w] = 'i'
            elif v and t == 'r': s.out(f'{v}.l=[]\nfor {i}<{K}: {v}.l.push({i}+{a})\n{v}.k=(sum {v}.l)%1009\n{v}.l={v}.l[-3:]', f'{v}.l=[]\nfor {i} in range({K}): {v}.l.append({i}+{b})\n{v}.k=sum({v}.l)%1009\n{v}.l={v}.l[-3:]')
            elif v and t == 'ml': k = r.randrange(7); s.out(f'{v}[{k}]=[]\nfor {i}<{K}: {v}[{k}].push({i}*{a})\n{v}[{k}]=[(sum {v}[{k}])%1009,len {v}[{k}]]', f'{v}[{k}]=[]\nfor {i} in range({K}): {v}[{k}].append({i}*{b})\n{v}[{k}]=[sum({v}[{k}])%1009,len({v}[{k}])]')
            elif v and t == 'mi':
                w = s.new('i'); s.out(f'for {i}<{K}: {v}["{{{i}}}k"]+={i}\n{w}=(sum k,z in {v}: z*len k)%1009+len {v}\nfor {i}<{K}: del({v},"{{{i}}}k")', f'for {i} in range({K}): {v}[f"{{{i}}}k"]={v}.get(f"{{{i}}}k",0)+{i}\n{w}=sum(z*len(k) for k,z in {v}.items())%1009+len({v})\nfor {i} in range({K}): del {v}[f"{{{i}}}k"]'); s.sc[-1][w] = 'i'
        elif c == 13 and s.fn: 
            f, ps, t = r.choice(s.fn); a = [s.ex(x, 1) for x in ps]; v = s.new(t); s.out(f'{v}={f}({",".join(x[0] for x in a)})', f'{v}={f}({",".join(x[1] for x in a)})'); s.sc[-1][v] = t
        elif d > 0:
            i = s.new('i'); k = r.randrange(2, 9); L = s.pick('lli') if r.random() < .4 else None
            if L: i = s.new('li'); s.out(f'for {i} in copy {L}:', f'for {i} in {L}[:]:'); s.sc.append({i: 'li'})
            else: s.out(f'for {i}<{k}:', f'for {i} in range({k}):'); s.sc.append({i: 'i'})
            s.depth += 1; s.out('_=0')
            for _ in range(r.randrange(2, 6)): s.stmt(d-1)
            s.depth -= 1; s.sc.pop()
    def show(s):
        for c in s.sc:
            for v, t in c.items():
                if t in ('i', 's'): s.out(f'"{v} {{{v}}}"', f'print("{v}",{v})')
                elif t in ('li', 'ls'): s.out(f'"{v} {{len {v}}} {{{v}}}"', f'print("{v}",len({v}),*{v})' if True else '')
                elif t in ('lli', 'lls'): s.out(f'for q in {v}: "{v} {{len q}} {{q}}"', f'for q in {v}: print("{v}",len(q),*q)')
                elif t == 'r': s.out(f'"{v} {{dump {v}}}"', f'print("{v}",dump({v}))')
                elif t == 'lr': s.out(f'for q in {v}: "{v} {{dump q}}"', f'for q in {v}: print("{v}",dump(q))')
                elif t == 'v': s.out(f'"{v} {{{v}.a}} {{{v}.b}}"', f'print("{v}",{v}.a,{v}.b)')
                elif t == 'lv': s.out(f'for q in {v}: "{v} {{q.a}} {{q.b}}"', f'for q in {v}: print("{v}",q.a,q.b)')
                elif t == 'mi': s.out(f'for q in sort keys {v}: "{v} {{q}} {{{v}[q]}}"', f'for q in sorted({v}): print("{v}",q,{v}[q])')
                elif t == 'ml': s.out(f'for q in sort keys {v}: "{v} {{q}} {{{v}[q]}}"', f'for q in sorted({v}): print("{v}",q,*{v}[q])')
    def program(s):
        s.m = ['struct R k t l n', 'struct V a b', 'dump(x)=', ' o=""', ' d=0', ' while x and d<4:', '  o+="{x.k},{x.t},{sum x.l},{len x.l};"', '  x=x.n', '  d+=1', ' o']
        s.p = ['import sys', 'class R:', ' def __init__(s,k,t,l,n): s.k,s.t,s.l,s.n=k,t,l,n', 'class V:', ' def __init__(s,a,b): s.a,s.b=a,b', 'def dump(x):', ' o="";d=0', ' while x and d<4: o+=f"{x.k},{x.t},{sum(x.l)},{len(x.l)};";x=x.n;d+=1', ' return o']
        for j in range(s.r.randrange(0, 4)):
            ps = [s.r.choice(['i', 's', 'li', 'lli', 'r', 'v', 'lv']) for _ in range(s.r.randrange(1, 4))]; t = s.r.choice(['i', 's', 'li', 'lli', 'ls', 'r', 'v', 'lv']); ns = [f'a{j}{k}' for k in range(len(ps))]
            s.sc = [dict(zip(ns, ps))]; s.out(f'f{j}({",".join(ns)})=', f'def f{j}({",".join(ns)}):'); s.depth = 1
            for _ in range(s.r.randrange(2, 6)): s.stmt(1)
            e = s.ex(t); s.out(e[0], 'return '+e[1]); s.depth = 0; s.fn.append((f'f{j}', ps, t))
        s.sc = [{'mi0': 'mi', 'ml0': 'ml'}]; s.out('mi0={}\nmi0["q"]=1\nml0={}\nml0[1].push(2)', 'mi0={"q":1}\nml0={1:[2]}')
        for _ in range(s.r.randrange(6, 16)): s.stmt(2)
        s.show(); return '\n'.join(s.m)+'\n', '\n'.join(s.p)+'\n'
def one(seed):
    m, p = G(seed).program(); d = tempfile.mkdtemp(); open(d+'/p.py', 'w', encoding='utf-8').write(p); w = subprocess.run([sys.executable, d+'/p.py'], capture_output=True, text=True, timeout=20)
    if w.returncode: return seed, 'python: '+w.stderr[-200:], m
    want = '\n'.join(l.rstrip() for l in w.stdout.split('\n'))
    for c in ('native', 'stress', 'minor', 'gen', 'small'):
        try: M.build(m, d+'/t', **CFG[c]); r = subprocess.run([d+'/t'], capture_output=True, timeout=10); g = '\n'.join(l.rstrip() for l in r.stdout.decode(errors='replace').split('\n'))
        except Exception as e: return seed, f'{c}: {type(e).__name__} {str(e)[-300:]}', m
        if g != want or r.returncode:
            x, y = g.split('\n'), want.split('\n'); i = next((i for i in range(min(len(x), len(y))) if x[i] != y[i]), min(len(x), len(y))); return seed, f'{c}: exit {r.returncode} line {i+1}: got {x[i:i+1]} want {y[i:i+1]} {r.stderr[:80]}', m
    return seed, None, m
if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100; a = int(sys.argv[2]) if len(sys.argv) > 2 else 0; bad = 0
    for seed, e, m in ThreadPoolExecutor(4).map(one, range(a, a+n)):
        if e: bad += 1; print('FAIL', seed, e[:400]); open(f'{tempfile.gettempdir()}/heapfuzz{seed}.mo', 'w', encoding='utf-8').write(m)
    print(f'{n-bad}/{n} random heap programs agree with Python'); sys.exit(bad > 0)
