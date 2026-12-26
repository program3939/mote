"""Mote 2 type inference: whole program, no annotations.

Types live in cells that are unified (references) or promoted (numbers: bit -> natural of b bits -> int -> float).
The bit width is part of the type: b < 63 means 'never negative and below 2^b', 63 means any int.  It selects
storage sizes and cheap unsigned division.  Functions are specialised per incompatible argument types."""
from parse import N, Err, walk

STEPS = (1, 8, 16, 31, 32, 48, 62, 63)
def step(b): return next(s for s in STEPS if s >= min(b, 63))
FIXED = {'u8': ('i', 8), 'u16': ('i', 16), 'u32': ('i', 32), 'i32': ('i', 63), 'i64': ('i', 63), 'f32': ('f', 0), 'f64': ('f', 0)}
NAMES = {'i': 'int', 'f': 'float', 'S': 'string', 'L': 'list', 'X': 'matrix', 'M': 'map', 'R': 'struct', 'T': 'tuple', 'N': 'nil', 'V': 'nothing', None: 'unknown'}
REF = ('L', 'X', 'M', 'R')

class C:
    """type cell"""
    __slots__ = ('up', 'k', 'b', 'a', 'n', 'fix')
    def __init__(s, k=None, b=0, a=(), n=None, fix=None): s.up, s.k, s.b, s.a, s.n, s.fix = None, k, b, list(a), n, fix
def F(c):
    if c is None: return C()
    while c.up is not None: c = c.up
    return c
def show(c, d=0):
    c = F(c)
    if d > 3: return '..'
    if c.k == 'R': return c.n
    return NAMES[c.k]+(f'({", ".join(show(x, d+1) for x in c.a)})' if c.a else '')

class Inst:
    def __init__(s, f, n): s.f, s.name, s.ps, s.vars, s.ret, s.ty, s.calls, s.round = f, n, [C() for _ in f['ps']], {}, C(), {}, {}, -1

I = lambda b: C('i', step(b)); FL = lambda: C('f'); S = lambda: C('S'); V = lambda: C('V')
PSEUDO = {'arg': lambda: I(63), 'args': lambda: C('L', a=[S()]), 'input': S, 'lines': lambda: C('L', a=[S()]), 'words': lambda: C('L', a=[S()]), 'ints': lambda: C('L', a=[I(63)]), 'line': S, 'time': FL, 'inf': FL, 'pi': FL}
MATH = {'sqrt', 'exp', 'log', 'sin', 'cos', 'tan', 'atan', 'atan2', 'pow'}

def recurrences(body, known):
    """d=[i<n: .. d[i-1] ..] as the first assignment of d fills d in order, reading its own earlier elements"""
    out = set()
    for st in walk(body):
        if st.k == 'aug' and st.a[0].k == 'var': known.add(st.a[0].a[0])
        if st.k != 'set': continue
        if len(st.a[0]) == len(st.a[1]) == 1 and st.a[0][0].k == 'var' and st.a[1][0].k == 'comp':
            v = st.a[0][0].a[0]
            if v not in known and any(n.k == 'var' and n.a[0] == v for n in walk(st.a[1][0].a[1])): st.a[1][0].rec = v; out.add(v)
        for t in st.a[0]: known |= {n.a[0] for n in walk(t) if n.k == 'var'} if t.k in ('var', 'tup') else set()
    return out
def split(body, keep, params):
    """give independent lifetimes of a variable their own names, so that a name can be reused with another type"""
    order = [n for n in walk(body) if n.k == 'var']; pos = {id(n): i for i, n in enumerate(order)}; refs = {}
    for n in order: refs.setdefault(n.a[0], []).append(n)
    cnt = [0]
    def names(st): return [t for t in st.a[0] if t.k == 'var'] if st.k == 'set' else []
    def block(b, loops):
        for i, st in enumerate(b):
            for t in names(st):
                v = t.a[0]
                if v in keep or len(refs.get(v, ())) < 2 or not multi.get(v): continue
                inside = [n for n in walk(b[i:]) if n.k == 'var' and n.a[0] == v]; rhs = {id(n) for n in walk(st.a[1]) if n.k == 'var'}; ids = {id(n) for n in inside}; p = pos[id(t)]
                rest = [n for n in refs[v] if id(n) not in ids]
                if any(pos[id(n)] > p for n in rest) or not rest and not any(id(n) in rhs for n in inside): continue                    # used after this block, or nothing to separate
                ok = True
                for lb in loops:                                       # earlier uses in an enclosing loop would see the new value next time round
                    e = [n for n in walk(lb) if n.k == 'var' and n.a[0] == v and id(n) not in ids]
                    if e or any(id(n) in rhs for n in inside):
                        first = next((q for q in lb if isinstance(q, N) and any(n.k == 'var' and n.a[0] == v for n in walk(q))), None)
                        if not (first is not None and first is not st and any(x.a[0] == v for x in names(first)) and not any(n.k == 'var' and n.a[0] == v for n in walk(first.a[1]))): ok = False
                if not ok: continue
                cnt[0] += 1; u = f'{v.split(".")[0]}.s{cnt[0]}'; new = [n for n in inside if id(n) not in rhs]
                for n in new: n.a = (u,)
                refs[v] = [n for n in refs[v] if n.a[0] == v]; refs[u] = new; multi[u] = sum(1 for n in new if id(n) in defs)
            if st.k == 'if': block(st.a[1], loops); block(st.a[2], loops)
            elif st.k in ('for', 'while'): block(st.a[1], loops+[([st.a[0]] if st.k == 'while' else [])+st.a[1]])                      # the condition is read again after every round
    defs = {id(t) for n in walk(body) if n.k == 'set' for t in names(n)}; multi = {}
    for n in order:
        if id(n) in defs: multi[n.a[0]] = multi.get(n.a[0], 0)+1
    for v in list(multi): multi[v] = multi[v] > 1 or v in params
    block(body, [])

class Infer:
    def __init__(s, main, p, again=False):
        s.p = p; s.funcs = p.funcs; s.insts = {k: [] for k in p.funcs}; s.fields = {n: {f: C() for f in fs} for n, fs in p.structs.items()}; s.shared = set(); s.nilable = set(); s.shrinks = s.guess = s.open = False
        s.main = Inst(dict(name='main', ps=[], body=main, locals=p.assigned, ln=0), 'main'); s.gl = p.assigned
        if again: return
        used = {n.a[0] for f in p.funcs.values() for n in walk(f['body']) if n.k == 'var' and n.a[0] not in f['locals']} | {x for f in p.funcs.values() for n in walk(f['body']) if n.k in ('set', 'aug') for t in (n.a[0] if n.k == 'set' else [n.a[0]]) for x in ([t.a[0]] if t.k == 'var' else []) if x not in f['locals']}
        split(main, used | recurrences(main, set()), [])
        for f in list(p.funcs.values()): split(f['body'], {n for n in used if n not in f['locals']} | recurrences(f['body'], set(f['ps']) | {n for n in used if n not in f['locals']}), f['ps']); s.fixtail(f)
    def fixtail(s, f):
        """turn the value position of a function body into return statements"""
        def tail(b):
            if not b: return b
            x = b[-1]
            if x.k == 'expr': return b[:-1]+[N('return', x.a[0][0] if len(x.a[0]) == 1 else N('tup', x.a[0], ln=x.ln), 1, ln=x.ln)]
            if x.k == 'if' and x.a[2]: return b[:-1]+[N('if', x.a[0], tail(x.a[1]), tail(x.a[2]), ln=x.ln)]
            return b
        f['body'] = tail(f['body'])
    def run(s):
        for s.pas in range(60):
            s.changed = s.open = False; s.inst(s.main); s.guess = False
            if not s.changed:
                if not s.open: break
                s.guess = True                                    # nothing left to learn: x+=1 on an unknown place means a number
        else: raise Err('internal: type inference did not converge')
        return s
    def bad(s, e, m): raise Err(f'line {e.ln}: {m}')

    # ---- cells
    def flow(s, d, c, e=None):
        """value of type c goes into a place of type d"""
        d, c = F(d), F(c)
        if d is c or c.k is None: return
        if c.k in ('i', 'f', 'S', 'V'):
            if d.k is None: d.k, d.b = c.k, c.b; s.changed = True
            elif d.fix: 
                if d.k != 'f' and c.k == 'f' or c.k not in 'if': s.bad(e, f'cannot store {show(c)} in a typed array')
            elif d.k == c.k:
                if c.b > d.b: d.b = c.b; s.changed = True
            elif d.k == 'i' and c.k == 'f': d.k, d.b = 'f', 0; s.changed = True
            elif d.k == 'f' and c.k == 'i': pass
            elif d.k == 'N' or c.k == 'V' or d.k == 'V': s.bad(e, f'{show(c)} used where {show(d)} is expected')
            else: s.bad(e, f'{show(c)} used where {show(d)} is expected')
        elif c.k == 'T':
            if d.k is None: d.k, d.a = 'T', [C() for _ in c.a]; s.changed = True
            if d.k != 'T' or len(d.a) != len(c.a): s.bad(e, f'{show(c)} used where {show(d)} is expected')
            for x, y in zip(d.a, c.a): s.flow(x, y, e)
        elif c.k == 'N':
            if d.k is None: d.k = 'N'; s.changed = True
            elif d.k not in REF+('N',): s.bad(e, f'nil used where {show(d)} is expected')
            elif d.k == 'R': s.nilable.add(d.n)
        else: s.unify(d, c, e)
    def unify(s, d, c, e):
        d, c = F(d), F(c)
        if d is c: return
        if 'N' in (d.k, c.k): s.nilable |= {q.n for q in (d, c) if q.k == 'R'}
        if d.k in (None, 'N') and not (d.k == 'N' and c.k not in REF+('N', None)): s.changed |= d.k != c.k; d.up = c; return
        if c.k in (None, 'N') and not (c.k == 'N' and d.k not in REF+('N',)): s.changed |= d.k != c.k; c.up = d; return
        if d.k in 'if' and c.k in 'if':
            if d.fix or c.fix:
                if d.fix != c.fix: s.bad(e, 'typed arrays of different element types')
            s.changed |= d.k != c.k or d.b != c.b; f = 'f' in (d.k, c.k); c.b = 0 if f else max(c.b, d.b); c.k = 'f' if f else 'i'; d.up = c; return
        if d.k != c.k or d.k == 'R' and d.n != c.n or len(d.a) != len(c.a): s.bad(e, f'{show(c)} used where {show(d)} is expected')
        d.up = c
        for x, y in zip(d.a, c.a): s.unify(x, y, e)
    def compat(s, d, c, n=0):
        d, c = F(d), F(c)
        if d is c or d.k is None or c.k is None or n > 6: return True
        if 'N' in (d.k, c.k): return d.k in REF+('N',) and c.k in REF+('N',)
        return d.k == c.k and d.n == c.n and d.fix == c.fix and len(d.a) == len(c.a) and all(s.compat(x, y, n+1) for x, y in zip(d.a, c.a))

    # ---- functions
    def inst(s, i):
        if i.round == s.pas: return
        i.round = s.pas; o = getattr(s, 'cur', None); s.cur = i
        for p, c in zip(i.f['ps'], i.ps): s.flow(s.var(p), c)
        s.block(i.f['body']); s.cur = o
    def var(s, n):
        i = s.cur
        if '.' in n or n in i.f['locals']: return i.vars.setdefault(n, C())
        if i is not s.main and n in s.gl: s.shared.add(n)
        return s.main.vars.setdefault(n, C())
    def isvar(s, n): return '.' in n or n in s.cur.f['locals'] or n in s.gl
    def call(s, e, name, args):
        f = s.funcs[name]
        if len(f['ps']) != len(args): s.bad(e, f'{name} takes {len(f["ps"])} arguments, got {len(args)}')
        i = s.cur.calls.get(id(e))
        if i is None or not all(s.compat(p, a) for p, a in zip(i.ps, args)):
            i = next((i for i in s.insts[name] if all(s.compat(p, a) for p, a in zip(i.ps, args))), None)
            if i is None:
                if len(s.insts[name]) > 40: s.bad(e, f'too many specialisations of {name}')
                i = Inst(f, name+(f'.{len(s.insts[name])}' if s.insts[name] else '')); s.insts[name].append(i)
            s.cur.calls[id(e)] = i; s.changed = True
        for p, a in zip(i.ps, args): s.flow(p, a, e)
        s.inst(i); return i.ret

    # ---- statements
    def block(s, b):
        for x in b: s.stmt(x)
    def assign(s, t, c, e):
        if t.k == 'tup':
            c = F(c)
            if c.k is None: return
            if c.k == 'T':
                if len(c.a) != len(t.a[0]): s.bad(e, f'{len(t.a[0])} names for {len(c.a)} values')
                for x, y in zip(t.a[0], c.a): s.assign(x, y, e)
            elif c.k == 'L':
                for x in t.a[0]: s.assign(x, c.a[0], e)
            else: s.bad(e, f'cannot unpack {show(c)}')
        elif t.k == 'var': s.flow(s.var(t.a[0]), c, e)
        else:
            if t.k == 'idx' and F(s.t(t.a[0])).k == 'S': s.bad(t, 'strings cannot be modified')
            s.flow(s.t(t), c, e)
    def stmt(s, x):
        k, a = x.k, x.a
        if k == 'set':
            tg, vs = a
            if len(tg) > 1 and len(vs) == 1: vc = s.t(vs[0]); return s.assign(N('tup', tg, ln=x.ln), vc, x)
            if len(tg) != len(vs): s.bad(x, f'{len(tg)} names for {len(vs)} values')
            cs = [s.t(v) for v in vs]
            for t, c, v in zip(tg, cs, vs):
                if v.k == 'bin' and v.a[0] == '+' and t.k == 'var' and v.a[1].k == 'var' and v.a[1].a[0] == t.a[0] and F(c).k == 'i' and F(s.t(v.a[2])).b <= 16 and F(s.var(t.a[0])).b < 63: c = I(62)
                s.assign(t, c, x)
        elif k == 'aug':
            t, o, v = a; tc = s.t(t); vc = s.t(v); T = F(tc); Q = F(vc)
            if T.k == 'R' and T.n+'_'+s.OPS.get(o, '') in s.funcs: x.k, x.a = 'set', ([t], [N('bin', o, t, v, ln=x.ln)]); return s.stmt(x)
            if o == '+' and T.k == 'L':
                if Q.k == 'L' and (F(T.a[0]).k not in REF+('N',) or s.compat(T, Q)): s.unify(T, Q, x); x.a = (t, 'extend', v)
                else: s.flow(T.a[0], vc, x); x.a = (t, 'push', v)
                return
            if o == '+' and T.k is None and Q.k in ('R', 'T', 'M') and not (Q.k == 'R' and Q.n+'_add' in s.funcs): r = s.site(x, 'L', 1); s.flow(r.a[0], vc, x); s.flow(tc, r, x); x.a = (t, 'push', v); return       # nothing to add: append
            if o in ('extend', 'push'):
                if o == 'push': s.flow(T.a[0], vc, x)
                else: s.unify(T, Q, x)
                return
            if T.k is None and not s.guess: s.open |= Q.k is not None; return
            if T.k is None and Q.k is not None: r = I(62) if Q.k == 'i' and Q.b <= 16 and o == '+' else I(63) if Q.k == 'i' else vc; T = F(r) if Q.k == 'i' else T
            else: r = s.arith(x, o, tc, vc)
            if o == '+' and F(r).k == 'i' and Q.b <= 16 and T.b < 63: r = I(62)
            s.assign(t, r, x)
        elif k == 'expr':
            for j, e in enumerate(a[0]): a[0][j] = q = s.shown(e); s.t(q)
        elif k == 'if': s.t(a[0]); s.block(a[1]); s.block(a[2])
        elif k == 'while': s.t(a[0]); s.block(a[1])
        elif k == 'for': s.gens(a[0], a[1]); s.block(a[1])
        elif k == 'return':
            if s.cur is s.main: s.bad(x, 'return outside a function')
            if a[0] is not None: s.flow(s.cur.ret, s.t(a[0]), x)
        elif k in ('break', 'continue'): pass
        else: s.bad(x, f'statement {k}')
    def gens(s, gs, body):
        for i, g in enumerate(gs):
            if g.k == 'inf':
                n = g.a[0]
                for q in walk([body, gs[i+1:]]):
                    if q.k == 'idx' and any(y.k == 'var' and y.a[0] == n for y in q.a[1]) and not any(y.k == 'var' and y.a[0] == n for y in walk(q.a[0])):
                        d = next(j for j, y in enumerate(q.a[1]) if y.k == 'var' and y.a[0] == n); bc = F(s.t(q.a[0]))
                        if bc.k is None: g = None; break
                        src = N('dim', q.a[0], d, ln=g.ln) if bc.k == 'X' or d == 0 else N('dim', N('idx', q.a[0], q.a[1][:d], ln=g.ln), 0, ln=g.ln)
                        if d and bc.k != 'X' and any(y.k == 'var' and y.a[0] in {b for h in gs[i+1:] for b in ([h.a[0]] if h.k in ('rng', 'inf') else h.a[0] if h.k == 'each' else [])} for y in walk(q.a[1][:d])): continue
                        g.k, g.a = 'rng', (n, N('num', 0), src, None, False); break
                else: s.bad(g, f'cannot infer the range of {n.split(".")[0]}; write {n.split(".")[0]}<n')
            if g is None: continue
            if g.k == 'if': s.t(g.a[0])
            elif g.k == 'rng':
                n, lo, hi, st, inc = g.a; L, H = F(s.t(lo)), F(s.t(hi)); T = F(s.t(st)) if st else None
                if L.k == 'f' or T and T.k == 'f': s.bad(g, 'ranges need integers')
                if H.k not in ('i', 'f', None): s.bad(g, f'range bound is a {show(H)}')
                down = st is not None and st.k == 'num' and st.a[0] < 0
                if L.k is None or H.k is None: continue
                if down: b = L.b if L.b < 63 else 62 if hi.k == 'num' and hi.a[0] >= (0 if inc else -1) else 63
                else: b = 63 if L.b == 63 else 62 if H.k == 'f' or H.b == 63 else max(H.b, L.b)
                s.flow(s.var(n), I(b), g)
            elif g.k == 'each':
                ns, x = g.a; c = F(s.t(x)); vs = [s.var(n) for n in ns]
                if c.k is None: continue
                if c.k == 'L':
                    q = F(c.a[0])
                    if len(ns) == 1: s.flow(vs[0], q, g)
                    elif q.k == 'T' and len(q.a) == len(ns):
                        for v, y in zip(vs, q.a): s.flow(v, y, g)
                    elif len(ns) == 2 and q.k is not None: s.flow(vs[0], I(32), g); s.flow(vs[1], q, g)
                elif c.k == 'M':
                    s.flow(vs[0], c.a[0], g)
                    if len(ns) == 2: s.flow(vs[1], c.a[1], g)
                elif c.k == 'S': 
                    if len(ns) == 2: s.flow(vs[0], I(32), g)
                    s.flow(vs[-1], I(8), g)
                elif c.k == 'X' and len(ns) == 1: s.flow(vs[0], c.a[0], g)
                else: s.bad(g, f'cannot iterate {show(c)}')

    # ---- expressions
    def t(s, e):
        c = s.cur.ty.get(id(e))
        if c is None: c = s.cur.ty[id(e)] = C()
        r = s.ex(e)
        if r is not None: s.cur.ty[id(e)] = r                 # the real cell, so that assignments reach variables, fields and elements
        return s.cur.ty[id(e)]
    def num(s, e, c):
        c = F(c)
        if c.k not in ('i', 'f', None): s.bad(e, f'number expected, got {show(c)}')
        return c
    def arith(s, e, o, l, r):
        l, r = F(l), F(r)
        if l.k is None or r.k is None:
            q = l if r.k is None else r
            if q.k not in ('i', 'f', 'S') or q.k == 'S' and o != '+': return None
            if not s.guess: s.open = True; return None
            return FL() if q.k == 'f' or o == '/' else S() if q.k == 'S' else I(q.b)          # recursion: the unknown side is the result being computed
        if o == '+' and l.k == r.k == 'S': return S()
        if o == '+' and l.k == r.k == 'L': s.unify(l, r, e); return F(r)
        if o == '*' and l.k == 'S' and r.k == 'i': return S()
        if o == '*' and l.k == 'L' and r.k == 'i': return l
        if l.k not in 'if' or r.k not in 'if': s.bad(e, f'operator {o} does not work on {show(l)} and {show(r)}')
        if o == '/': return FL()
        if 'f' in (l.k, r.k):
            if o in ('&', '|', '^', '<<', '>>', '>>>'): s.bad(e, f'operator {o} needs integers')
            return FL()
        a, b = l.b, r.b; nat = a < 63 and b < 63
        if o == '+': return I(max(a, b)+1 if nat else 63)
        if o == '*': return I(a+b if nat and a+b <= 62 else 63)
        if o == '//': return I(a if nat else 63)
        if o == '%': return I(min(a, b) if nat else b if b < 63 else 63)
        if o == '&': return I(min(a, b) if a < 63 or b < 63 else 63)
        if o in ('|', '^'): return I(max(a, b))
        if o == '>>': return I(a)
        if o == '>>>': return I(max(1, min(a, 64)-e.a[2].a[0]) if e.k == 'bin' and e.a[2].k == 'num' and 0 < e.a[2].a[0] < 64 else 63)
        if o == '**': return I(63)
        if o == '<<': return I(a+e.a[2].a[0] if a < 63 and e.k == 'bin' and e.a[2].k == 'num' and a+e.a[2].a[0] <= 62 else 63)
        return I(63)
    def ex(s, e):
        k, a = e.k, e.a
        if k == 'num':
            v = a[0]
            if isinstance(v, float): return FL()
            return I(63 if v < 0 or v >= 1 << 62 else max(1, v.bit_length()))
        if k == 'str': return S()
        if k == 'nil': return C('N')
        if k == 'fmt':
            for j, p in enumerate(a[0]):
                if not isinstance(p, bytes):
                    q = s.shown(p[0])
                    if q is not p[0]: a[0][j] = (q, p[1]); s.t(q)
            return S()
        if k == 'var':
            n = a[0]
            if s.isvar(n): return s.var(n)
            if n in PSEUDO: return s.cur.ty.get(('ps', n)) or s.cur.ty.setdefault(('ps', n), PSEUDO[n]())
            if n in s.funcs or n in s.fields: s.bad(e, f'{n} needs arguments')
            s.bad(e, f'unknown name {n}')
        if k == 'bin':
            o = a[0]; l = F(s.t(a[1])); r = F(s.t(a[2]))
            if s.overload(e, o, l, r): return s.ex(e)
            if o in ('and', 'or'): return I(1)
            if o == 'in':
                if r.k == 'M': s.flow(r.a[0], l, e)
                elif r.k not in ('S', 'L', None): s.bad(e, f'in needs a map, list or string')
                return I(1)
            if o in ('==', '!=', '<', '<=', '>', '>='):
                if None in (l.k, r.k): return I(1)
                if l.k in 'if' and r.k in 'if' or l.k == r.k == 'S' or l.k == r.k == 'T': return I(1)
                if l.k in REF+('N',) and r.k in REF+('N',) and o in ('==', '!='): s.flow(l, r, e); return I(1)
                s.bad(e, f'cannot compare {show(l)} with {show(r)}')
            if o == '**' and e.a[2].k == 'num' and isinstance(e.a[2].a[0], int) and e.a[2].a[0] < 0: return FL()
            if o == '%' and e.a[2].k == 'num' and l.k == 'i' and isinstance(a[2].a[0], int) and a[2].a[0] > 0: return I((a[2].a[0]-1).bit_length() or 1)
            if o == '**' and F(l).k == F(r).k == 'i' and a[1].k == a[2].k == 'num' and 0 <= a[1].a[0]**min(a[2].a[0], 64) < 1 << 62: return I((a[1].a[0]**a[2].a[0]).bit_length())
            return s.arith(e, o, l, r)
        if k == 'un':
            c = F(s.t(a[1]))
            if a[0] == '-' and c.k == 'R' and c.n+'_sub' in s.funcs: e.k, e.a = 'bin', ('-', N('num', 0, ln=e.ln), a[1]); return s.ex(e)
            if a[0] == 'not': return I(1)
            s.num(e, c); return None if c.k is None else FL() if c.k == 'f' else I(63)
        if k == 'cond': 
            s.t(a[0]); r = s.cur.ty[id(e)]
            for x in a[1:]: s.flow(r, s.t(x), x)
            return None
        if k == 'tup':
            r = F(s.cur.ty[id(e)])
            if r.k is None: r.k, r.a = 'T', [C() for _ in a[0]]; s.changed = True
            for x, y in zip(r.a, a[0]): s.flow(x, s.t(y), y)
            return None
        if k == 'lit':
            r = s.site(e, 'L', 1)
            for x in a[0]: s.flow(r.a[0], s.t(x), x)
            return r
        if k == 'mlit':
            r = s.site(e, 'X', 1)
            for x in a[0]:
                for y in x.a[0]: s.flow(r.a[0], s.t(y), y)
            return r
        if k == 'map':
            r = s.site(e, 'M', 2)
            for x, y in a[0]: s.flow(r.a[0], s.t(x), x); s.flow(r.a[1], s.t(y), y)
            return r
        if k == 'typed':
            s.num(e, s.t(a[1])); r = s.site(e, 'L', 1); q = F(r.a[0])
            if q.k is None: q.k, q.b = FIXED[a[0]]; q.fix = a[0]; s.changed = True
            return r
        if k == 'comp':
            s.gens(a[0], a[1]); b = s.t(a[1]); r = s.site(e, 'X' if s.ismat(a[0]) else 'L', 1); s.flow(r.a[0], b, e); return r
        if k == 'red':
            s.gens(a[1], a[2]); b = F(s.t(a[2])); g = [x for x in a[1] if x.k != 'if']; q = a[0]
            if q in ('any', 'all'): return I(1)
            if q == 'count': return I(62)
            if q in ('argmax', 'argmin'): return s.var(g[0].a[0] if g[0].k == 'rng' else g[0].a[0][0])
            if q == 'sort': r = s.site(e, 'L', 1); s.flow(r.a[0], s.var(g[0].a[0] if g[0].k == 'rng' else g[0].a[0][0]), e); return r
            return s.redt(e, q, b)
        if k == 'redarr':
            c = F(s.t(a[1]))
            if c.k is None: return None
            if c.k == 'M': b = F(c.a[0])
            elif c.k in 'LX': b = F(c.a[0])
            elif c.k == 'S': b = I(8)
            else: s.bad(e, f'{a[0]} needs a list, got {show(c)}')
            if a[0] in ('argmax', 'argmin'): return I(32)
            return I(1) if a[0] in ('any', 'all') else I(62) if a[0] == 'count' else s.redt(e, a[0], b)
        if k == 'nary':
            cs = [F(s.t(x)) for x in a[1]]
            if any(c.k is None for c in cs): return None
            if a[0] in ('max', 'min') and all(c.k == 'S' for c in cs): return S()
            for c in cs: s.num(e, c)
            if any(c.k == 'f' for c in cs): return FL()
            b = [c.b for c in cs]
            return I(min(b) if a[0] == 'min' and max(b) < 63 else max(b) if a[0] == 'max' and max(b) < 63 else 62 if a[0] == 'max' and min(b) < 63 else 63)
        if k == 'block': s.block(a[0]); return s.t(a[1])
        if k == 'dim': s.t(a[0]); return I(32)
        if k == 'slice':
            c = F(s.t(a[0]))
            for x in a[1:]:
                if x is not None: s.num(e, s.t(x))
            if c.k in ('L', 'S', None): return c
            s.bad(e, f'cannot slice {show(c)}')
        if k == 'fld':
            c = F(s.t(a[0]))
            if c.k in (None, 'N'):
                q = [n for n, f in s.fields.items() if a[1] in f]
                if len(q) == 1: s.flow(s.cur.ty[id(a[0])], C('R', n=q[0]), e); return s.fields[q[0]][a[1]]
                return None
            if c.k != 'R': s.bad(e, f'{show(c)} has no field {a[1]}')
            if a[1] not in s.fields[c.n]: s.bad(e, f'{c.n} has no field {a[1]}')
            return s.fields[c.n][a[1]]
        if k == 'idx': return s.index(e)
        if k == 'call': return s.builtin(e, a[0], a[1])
        s.bad(e, f'expression {k}')
    OPS = {'+': 'add', '-': 'sub', '*': 'mul', '//': 'div', '/': 'div', '%': 'mod', '**': 'pow'}
    def overload(s, e, o, l, r):
        """operators on a struct X call X_add, X_sub, X_mul, X_div, X_mod, X_pow and X_cmp; numbers are converted with X_int"""
        x = l.n if l.k == 'R' else r.n if r.k == 'R' else None
        if x is None or l.k in (None, 'N') or r.k in (None, 'N'): return False
        cmp = o in ('==', '!=', '<', '<=', '>', '>='); f = f'{x}_cmp' if cmp else f'{x}_{s.OPS.get(o)}'
        if f not in s.funcs: return False
        a = [q if c.k == 'R' or o == '**' else N('call', f'{x}_int', [q], ln=e.ln) for q, c in ((e.a[1], l), (e.a[2], r))]
        if cmp: e.a = (o, N('call', f, a, ln=e.ln), N('num', 0, ln=e.ln))
        else: e.k, e.a = 'call', (f, a)
        return True
    def shown(s, x):
        """expression in printing position: structs with X_str print through it"""
        c = F(s.t(x))
        if c.k == 'R' and c.n+'_str' in s.funcs: return N('call', c.n+'_str', [x], ln=x.ln)
        return x
    def redt(s, e, q, b):
        if b.k is None: return None
        if b.k == 'S' and q in ('max', 'min'): return S()
        s.num(e, b)
        if b.k == 'f': return FL()
        return I(b.b) if q in ('max', 'min') else I(62 if q == 'sum' and b.b <= 16 else 63)
    def ismat(s, gs): return len(gs) == 2 and all(g.k in ('rng', 'inf') for g in gs)
    def site(s, e, k, n):
        """type of an allocation site, created once per specialisation"""
        c = s.cur.ty.get(('site', id(e)))
        if c is None: c = s.cur.ty[('site', id(e))] = C(k, a=[C() for _ in range(n)])
        return F(c)
    def index(s, e):
        x, ix = e.a
        if x.k == 'idx' and len(ix) == 1 and len(x.a[1]) == 1 and F(s.t(x.a[0])).k == 'X': e.a = (x.a[0], x.a[1]+ix); return s.index(e)
        c = F(s.t(x)); cs = [s.t(i) for i in ix]
        if c.k is None:
            s.open = True
            if not s.guess: return None
            c.k, c.a = 'M', [C(), C()]; s.changed = True               # m[a][b]=x on a new inner container: a map
        if c.k == 'M':
            if len(ix) == 1: s.flow(c.a[0], cs[0], e)
            else:
                q = F(c.a[0])
                if q.k is None: q.k, q.a = 'T', [C() for _ in ix]; s.changed = True
                if q.k != 'T' or len(q.a) != len(ix): s.bad(e, 'map key has a different shape')
                for y, z in zip(q.a, cs): s.flow(y, z, e)
            return c.a[1]
        if c.k == 'T':
            if ix[0].k != 'num' or not -len(c.a) <= ix[0].a[0] < len(c.a): s.bad(e, 'tuple index must be a constant in range')
            return c.a[ix[0].a[0]]
        for i in cs:
            if F(i).k not in ('i', None): s.bad(e, f'index must be an integer, got {show(i)}')
        if c.k == 'X':
            if len(ix) != 2: s.bad(e, 'a matrix needs two indices')
            return c.a[0]
        if c.k == 'S': return I(8)
        if c.k != 'L': s.bad(e, f'cannot index {show(c)}')
        for _ in ix[1:]:
            c = F(c.a[0])
            if c.k is None: return None
            if c.k == 'S': return I(8)
            if c.k != 'L': s.bad(e, 'too many indices')
        return c.a[0]
    def builtin(s, e, f, args):
        if f in s.funcs: return s.call(e, f, [s.t(x) for x in args])
        if f in s.fields:
            fs = list(s.fields[f].values())
            if len(args) > len(fs): s.bad(e, f'{f} has {len(fs)} fields')
            for c, x in zip(fs, args): s.flow(c, s.t(x), x)
            return C('R', n=f)
        c = [F(s.t(x)) for x in args]; n = len(c)
        def want(*ks):
            if len(ks) != n: s.bad(e, f'{f} takes {len(ks)} arguments')
            for x, q in zip(c, ks):
                if x.k is not None and q != '*' and x.k not in q: s.bad(e, f'{f}: {show(x)} is not a valid argument')
            return all(x.k is not None for x in c)
        if f == 'len': return I(32) if want(('L', 'X', 'M', 'S')) else I(32)
        if f in ('sum', 'max', 'min') : s.bad(e, f'{f} is not a method')
        if f == 'int': 
            if n == 2: want('S', 'i'); return I(63)
            return (I(c[0].b) if c[0].k == 'i' else I(63)) if want('ifS') else I(63)
        if f == 'float': want('ifS'); return FL()
        if f == 'str':
            want('*')
            if c[0].k == 'R' and c[0].n+'_str' in s.funcs: e.a = (c[0].n+'_str', args); return s.ex(e)
            return S()
        if f == 'chr': want('i'); return S()
        if f in ('floor', 'ceil'): return I(63) if want('if') else None
        if f == 'abs': return (FL() if c[0].k == 'f' else I(min(c[0].b, 62))) if want('if') else None
        if f == 'ones': want('i'); return I(8)
        if f in MATH: want(*['if']*(2 if f in ('atan2', 'pow') else 1)); return FL()
        if f in ('push', 'insert') and c[0].k is None: r = s.site(e, 'L', 1); s.flow(r.a[0], c[-1], e); s.flow(s.t(e.a[1][0]), r, e); c[0] = F(s.t(e.a[1][0]))         # only lists can grow
        if f == 'push': 
            if want('L', '*'): s.flow(c[0].a[0], c[1], e)
            return V()
        if f == 'pop':
            if n == 2: want('L', 'i')
            else: want('L')
            s.shrinks = True; return c[0].a[0] if c[0].k == 'L' else None
        if f == 'insert':
            if want('L', 'i', '*'): s.flow(c[0].a[0], c[2], e)
            return V()
        if f == 'del':
            if want('M', '*'): s.flow(c[0].a[0], c[1], e)
            return V()
        if f == 'clear': want('LM'); s.shrinks = True; return V()
        if f == 'resize': want('L', 'i'); s.shrinks = True; return V()
        if f == 'split':
            if n == 1: want('S')
            else: want('S', 'S')
            return s.typed(e, 'L', S())
        if f == 'join': want('L', 'S'); return S()
        if f == 'find': want('S', 'S') if n == 2 else want('S', 'S', 'i'); return I(63)
        if f == 'replace': want('S', 'S', 'S'); return S()
        if f in ('upper', 'lower', 'trim'): want('S'); return S()
        if f in ('starts', 'ends'): want('S', 'S'); return I(1)
        if f in ('sort', 'rev', 'copy'):
            if not want('LS' if f == 'rev' else 'LM' if f == 'copy' else 'L'): return None
            if c[0].k == 'S': return S()
            r = s.site(e, c[0].k, len(c[0].a))
            for x, y in zip(r.a, c[0].a): s.unify(x, y, e)
            return r
        if f == 'keys': return s.typed(e, 'L', c[0].a[0]) if want('M') else None
        if f == 'vals': return s.typed(e, 'L', c[0].a[1]) if want('M') else None
        if f == 'swap': want('L', 'i', 'i'); return V()
        if f == 'get':
            if want('M', '*', '*'): s.flow(c[0].a[0], c[1], e); s.flow(c[0].a[1], c[2], e); return c[0].a[1]
            return None
        if f == 'put': return V()
        if f == 'read': want('S'); return S()
        if f == 'write': want('S', 'S'); return V()
        if f == 'exit': want('i'); return V()
        if f == 'flush': want(); return V()
        if f == 'run': want('L'); s.flow(c[0].a[0], S(), e) if c[0].k == 'L' else None; return I(63)       # other programs, the environment, files
        if f in ('env', 'warn'): want('S'); return S() if f == 'env' else V()
        if f in ('has', 'drop'): want('S'); return I(1)
        if f == 'exepath': want(); return S()
        if f == 'bytes': want('L'); return S()                                     # list of byte values -> string
        if f == 'bits': want('f'); return I(63)
        if f == 'mulhi': want('i', 'i'); return I(63)
        s.bad(e, f'unknown function {f}')
    def typed(s, e, k, el):
        r = s.site(e, k, 1); s.flow(r.a[0], el, e); return r
