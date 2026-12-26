"""Kernels: quantifiers and array bodies that only compute with numbers are handed to the lane engine as separate functions.

Decides what qualifies, inlines small numeric functions, proves (or checks once, in front) that every index is in range,
and connects parameters.  Everything else, and everything the engine finds unprofitable, stays in the ordinary scalar path."""
import re
from parse import N, Err, walk
from infer import F, C
import lanes

class No(Exception): pass
num = lambda x, ln=0: N('num', x, ln=ln)
OKFN = {'sqrt', 'abs', 'float', 'int', 'floor', 'ones'}

class K(lanes.Gen):
    """lane engine generating one function with scalar and array parameters"""
    def setup(s, scalars, arrays, node, outs):
        s.sc, s.given, s.node, s.outs = scalars, arrays, node, outs
        for n, (k, lo, hi) in scalars.items(): s.vt[n] = (k, lo, hi)
        for n, g in arrays.items(): a = s.arrs[n] = lanes.Arr(); a.ek, a.lo, a.hi, a.dims = g['ek'], g['lo'], g['hi'], [d if isinstance(d, int) else None for d in g['dims']]
    def aty(s, a):
        if a not in s.given: raise No('table')
        return s.given[a]['ty']
    def isbit(s, a): return False
    def static(s, a): return False
    def ptr(s, a, alt=False): return f'%p.{s.given[a]["n"]}'
    def range_of(s, a): return s.given[a]['lo'], s.given[a]['hi']
    def dim(s, a, d):
        q = s.given[a]['dims'][d]; return lanes.const(q) if isinstance(q, int) else lanes.V('i', f'%d.{s.given[a]["n"]}.{d}', 64, lo=0, hi=1 << 32)
    def ajoin(s, a, v=None, dims=None, bytes=False):
        if a in s.given: return s.arrs[a]
        return super().ajoin(a, v, dims, bytes)
    def alloc_dims(s, a, dims, alt=False): return s.ptr(a)
    def setdims(s, a, dims): pass
    def body(s, name):
        s.wv = {}; s.glob = []; s.gname = {}; s.decl = set(); s.md = []; s.ngr = 0; s.big = []; s.t = 0; s.alloc = {}; s.out = []; s.cur = {}; s.bind = {}; s.W = 0; s.mask = None; s.vecset = set()
        s.split = None; s.wraps = None; s.recur = None; s.minw = 8; s.group = None; s.isrec = None; s.liveall = False; s.nofrz = set(); s.insum = False; s.whilemask = False; s.fmain = True; s.cursor = []; s.blk = 'entry'; ps = []
        for j, (n, (k, lo, hi)) in enumerate(s.sc.items()):
            ps.append(f'{"double" if k == "f" else "i64"} %s{j}'); s.store(n, lanes.V('f', f'%s{j}', 64) if k == 'f' else lanes.V('i', f'%s{j}', 64, lo=lo, hi=hi))
        for n, g in s.given.items(): ps += [f'ptr noundef %p.{g["n"]}']+[f'i64 %d.{g["n"]}.{d}' for d, q in enumerate(g['dims']) if not isinstance(q, int)]
        rt = 'void'
        if s.outs == 'rec': s.recurrence('$last', s.node); r = lanes.V('i', s.op(f'load i64, ptr {s.wv["$last"]}'), 64, lo=lanes.I64[0], hi=lanes.I64[1]) if '$last' not in getattr(s, 'wvf', ()) else lanes.V('f', s.op(f'load double, ptr {s.wv["$last"]}'), 64)
        elif s.outs: s.comp(s.outs, s.node); r = None
        else: r = s.ex(s.node)
        if r is not None: rt = 'double' if r.k == 'f' else 'i64'; s.e(f'ret {rt} {s.tof(r) if rt == "double" else s.cast(r, 64)}')
        else: s.e('ret void')
        s.ret = rt; al = [f'  {k} = alloca {t}, align {a}' for k, (t, a) in s.alloc.items()]
        return '\n'.join([f'define internal {s.o.cc} {rt} @{name}({", ".join(ps)}) noinline #0 {{', 'start:']+al+['  br label %entry', 'entry:']+s.out+['}'])
    def gen(s, name):
        for s.round in range(70):
            s.changed = False; t = s.body(name)
            if not s.changed: return t
        raise No('no fixpoint')
    def profitable(s):
        """would the lane engine do something the scalar path cannot?"""
        s.body('probe'); x = s.node
        if s.outs == 'rec': return True
        if x[0] == 'red': return x[1] not in ('any', 'all') and s.use_lanes(x[2], x[3])
        gens, body = x[1], x[2]; dv = [s.trip(g) for g in gens]
        if s.tileable(gens, body, dv) or s.use_lanes(gens, body): return True
        idx = [n for n in lanes.walk(body) if n[0] == 'idx']
        return bool(idx) and s.arrs[s.outs].ek == 'i' and s.aty(s.outs)[1] <= 16 and all(s.arrs[n[1][1]].ek == 'i' and s.aty(n[1][1])[1] <= 16 for n in idx) and s.lanable(body) and s.trip(gens[-1]).c is not None and any(n[0] == 'red' or n[0] == 'bin' and n[1] == '%' for n in lanes.walk(body))

class Conv:
    """typed AST -> engine AST, with inlining and index ranges"""
    def __init__(s, g): s.g = g; s.sc = {}; s.ar = {}; s.checks = []; s.n = 0; s.loc = {}; s.rng = {}; s.self = None
    def fresh(s, n): s.n += 1; return f'{n.split(".")[0]}.k{s.n}'
    # ---- free names
    def scalar(s, i, n):
        c = F((i if '.' in n or i is s.g.inf.main or n in i.f['locals'] else s.g.inf.main).vars.get(n)); k = s.g.const.get(s.g.vkey(i, n))
        if k is not None: return ('num', k)
        if i is not s.g.i and n in i.f['locals']: raise No('local of an inlined function')
        if c.k not in ('i', 'f'): raise No(f'{n} is no number')
        s.sc[n] = ('f', 0, 0) if c.k == 'f' else ('i', *((0, (1 << c.b)-1) if c.b < 63 else lanes.I64)); return ('var', n)
    def array(s, i, x):
        """name of an array operand; it must be a plain variable from outside the kernel"""
        if x.k != 'var' or x.a[0] in s.loc: raise No('array expression')
        n = x.a[0]; k = s.g.vkey(i, n); c = F(i.ty.get(id(x)))
        if i is not s.g.i and n in i.f['locals']: raise No('local array')
        if n not in s.ar:
            if k in s.g.dir: z, ec, _, _ = s.g.dir[k]; s.ar[n] = dict(dims=list(z), ec=ec, dir=k)
            elif c.k in ('L', 'X') and F(c.a[0]).k in ('i', 'f'): s.ar[n] = dict(dims=[None]*(2 if c.k == 'X' else 1), ec=F(c.a[0]), dir=None)
            elif c.k == 'S': s.ar[n] = dict(dims=[None], ec=C('i', 8), dir=None)
            else: raise No('array type')
            t, w, x = s.g.st(s.ar[n]['ec']); ec = s.ar[n]['ec']
            if t in ('float',) or t == 'i32' and ec.b > 31 or ec.fix == 'i32': raise No('element type')
            s.ar[n] |= dict(n=len(s.ar), ty=('double', 64, False) if t == 'double' else (t, w*8, x == 'zext' and w < 4), ek='f' if t == 'double' else 'i', lo=0 if t != 'double' and ec.b < 63 else lanes.I64[0] if t != 'double' else 0, hi=0 if t == 'double' else (1 << ec.b)-1 if ec.b < 63 else lanes.I64[1], node=x)
        return n
    # ---- expressions
    def ex(s, i, e):
        k, a = e.k, e.a
        if k == 'num': return ('num', a[0])
        if k == 'var': n = a[0]; return ('var', s.loc[n]) if n in s.loc else s.scalar(i, n) if s.g.isvar(i, n) else s.no('input')
        if k == 'bin':
            if a[0] in ('in',) or any(F(i.ty.get(id(x))).k not in ('i', 'f') for x in a[1:]): raise No('operands')
            return ('bin', a[0], s.ex(i, a[1]), s.ex(i, a[2]))
        if k == 'un': return ('un', a[0], s.ex(i, a[1]))
        if k == 'cond': return ('cond', s.ex(i, a[0]), s.under(i, a[0], True, a[1]), s.under(i, a[0], False, a[2]))
        if k == 'bin' and a[0] in ('and', 'or') and not any(F(i.ty.get(id(x))).k not in ('i', 'f') for x in a[1:]): return ('bin', a[0], s.ex(i, a[1]), s.under(i, a[1], a[0] == 'and', a[2]))
        if k == 'nary': return ('nary', a[0], [s.ex(i, x) for x in a[1]])
        if k == 'dim': return ('dim', ('var', s.array(i, a[0])), a[1])
        if k == 'idx':
            c = F(i.ty.get(id(a[0])))
            if c.k not in ('L', 'X', 'S'): raise No('index')
            if s.self and a[0].k == 'var' and a[0].a[0] == s.self: return ('idx', ('var', '$last'), [s.ex(i, x) for x in a[1]])
            n = s.array(i, a[0])
            if len(a[1]) != len(s.ar[n]['dims']): raise No('partial index')
            for d, x in enumerate(a[1]): s.check(i, a[0], n, d, x)
            return ('idx', ('var', n), [s.ex(i, x) for x in a[1]])
        if k == 'call':
            if id(e) in i.calls: return s.inline(i, e)
            if a[0] == 'len' and len(a[1]) == 1: return ('dim', ('var', s.array(i, a[1][0])), 0)
            if a[0] not in OKFN or len(a[1]) != 1: raise No(a[0])
            return ('fn', a[0], s.ex(i, a[1][0]))
        if k == 'block': return s.block(i, a[0], a[1])
        if k == 'red':
            if a[0] == 'sort': raise No('sort')
            sv = dict(s.loc); gs = s.gens(i, a[1]); b = s.body(i, a[1], a[2]); s.loc = sv; return s.red(a[0], gs, b)
        if k == 'redarr' and a[0] not in ('argmax', 'argmin'):
            n = s.array(i, a[1]); u = s.fresh('e'); return ('red', a[0], [('each', u, ('var', n))], ('var', u))
        raise No(k)
    def no(s, m): raise No(m)
    def positive(s, e, yes):
        """loop variables starting at 0 that must be at least 1 when condition e is true (yes) or false"""
        k, a = e.k, e.a; z = lambda x, v: x.k == 'num' and x.a[0] == v
        if k == 'var': return {a[0]} if yes else set()
        if k == 'un' and a[0] == 'not': return s.positive(a[1], not yes)
        if k != 'bin': return set()
        o, x, y = a
        if o == '*' and yes or o == 'and' and yes or o == 'or' and not yes: return s.positive(x, yes) | s.positive(y, yes)
        if yes and (o in ('>', '!=') and z(y, 0) or o == '>=' and z(y, 1)) or not yes and (o in ('==', '<=') and z(y, 0) or o == '<' and z(y, 1)): return s.positive(x, True)
        if yes and (o in ('<', '!=') and z(x, 0) or o == '<=' and z(x, 1)) or not yes and o == '==' and z(x, 0): return s.positive(y, True)
        return set()
    def under(s, i, c, yes, e):
        """convert e knowing that condition c holds (yes) or not"""
        sv = dict(s.rng)
        for n in s.positive(c, yes):
            r = s.rng.get(n)
            if r and r[1].k == 'num' and r[1].a[0] == 0: s.rng[n] = (r[0], num(1), r[2], r[3])
        r = s.ex(i, e); s.rng.update({n: sv[n] for n in sv if s.rng.get(n)}); return r
    def body(s, i, gs, b):
        """quantifier body; a loop variable that the body changes is copied first"""
        asg = {t.a[0] for n in walk(b) if n.k in ('set', 'aug') for t in (n.a[0] if n.k == 'set' else [n.a[0]]) if t.k == 'var'}; pre = []
        for g in gs:
            if g.k == 'rng' and g.a[0] in asg: u = s.fresh(g.a[0]); pre.append(('set', [u], [('var', s.loc[g.a[0]])])); s.loc[g.a[0]] = u; s.rng[g.a[0]] = None
        r = s.ex(i, b)
        return r if not pre else ('block', pre+(r[1] if r[0] == 'block' else [('expr', [r])]))
    def red(s, k, g, b):
        rg = [x for x in g if x[0] != 'if']; cs = [x[1] for x in g if x[0] == 'if']
        if k in ('any', 'all') and len(rg) == 1 and rg[0][0] == 'rng' and g[0][0] != 'if':           # early exit search as a while loop, so that lanes can be recycled
            _, u, lo, hi, st, inc = rg[0]; h = s.fresh('h'); c = b
            for q in reversed(cs): c = ('bin', 'and', q, c) if k == 'any' else ('bin', 'or', ('un', 'not', q), c)
            go = ('un', 'not', c) if k == 'any' else c; more = ('bin', '<=' if inc else '<', ('var', u), ('var', h))
            return ('block', [('set', [u], [lo]), ('set', [h], [('bound', hi, inc)]), ('while', ('bin', 'and', more, go), [('set', [u], [('bin', '+', ('var', u), st)])]), ('expr', [more if k == 'any' else ('un', 'not', more)])])
        return ('red', k, g, b)
    def gens(s, i, gs):
        out = []
        for g in gs:
            if g.k == 'if': out.append(('if', s.ex(i, g.a[0]))); continue
            if g.k != 'rng' or g.a[3] is not None: raise No('generator')
            n, lo, hi, st, inc = g.a; L, H = s.ex(i, lo), s.ex(i, hi); u = s.fresh(n); s.rng[n] = (i, lo, hi, inc); s.loc[n] = u; out.append(('rng', u, L, H, ('num', 1), inc))
        return out
    def block(s, i, b, v):
        r = s.stmts(i, b)+[('expr', [s.ex(i, v)])]
        while r[-1][1][0][0] == 'block': r = r[:-1]+r[-1][1][0][1]
        return r[0][1][0] if len(r) == 1 else ('block', r)
    def stmts(s, i, b):
        r = []
        for x in b:
            k, a = x.k, x.a
            if k == 'set':
                if any(t.k != 'var' for t in a[0]) or len(a[0]) != len(a[1]): raise No('target')
                vs = [s.ex(i, v) for v in a[1]]; ns = []
                for t in a[0]:
                    if t.a[0] not in s.loc: s.loc[t.a[0]] = s.fresh(t.a[0])
                    ns.append(s.loc[t.a[0]])
                r.append(('set', ns, vs))
            elif k == 'aug':
                if a[0].k != 'var' or a[0].a[0] not in s.loc: raise No('target')
                n = s.loc[a[0].a[0]]; r.append(('set', [n], [('bin', a[1], ('var', n), s.ex(i, a[2]))]))
            elif k == 'while': r.append(('while', s.ex(i, a[0]), s.stmts(i, a[1])))
            elif k == 'if': r.append(('if', s.ex(i, a[0]), s.stmts(i, a[1]), s.stmts(i, a[2])))
            else: raise No(k)
        return r
    def inline(s, i, e):
        c = i.calls[id(e)]; f = c.f; b = f['body']
        if s.g.reaches(c, c) or len(list(walk(b))) > 150 or not b or b[-1].k != 'return' or b[-1].a[0] is None or any(n.k == 'return' for n in walk(b[:-1])) or F(c.ret).k not in ('i', 'f'): raise No('call')
        sv, sr = dict(s.loc), dict(s.rng); pre, new = [], {}; asg = {t.a[0] for n in walk(b) if n.k in ('set', 'aug') for t in (n.a[0] if n.k == 'set' else [n.a[0]]) if t.k == 'var'}
        for p, x in zip(f['ps'], e.a[1]):
            pc = F(c.ps[f['ps'].index(p)])
            if pc.k not in ('i', 'f'): raise No('array argument')
            u = s.fresh(p); pre.append(('set', [u], [s.ex(i, x)])); new[p] = u
        s.loc = {k: v for k, v in s.loc.items() if '.' in k and k not in asg}; s.loc = new
        s.args = getattr(s, 'args', {}); r = s.block(c, b[:-1], b[-1].a[0]); s.loc = sv; s.rng = sr; return ('block', pre+(r[1] if r[0] == 'block' else [('expr', [r])]))
    # ---- index ranges
    def check(s, i, arr, n, d, x):
        q = s.g.vkey(i, n)
        if x.k == 'var' and s.rng.get(x.a[0]):
            hi = s.rng[x.a[0]][2]
            if hi.k == 'dim' and hi.a[0].k == 'var' and hi.a[0].a[0] == n and hi.a[1] == d and not s.rng[x.a[0]][3] and s.rng[x.a[0]][1].k == 'num' and s.rng[x.a[0]][1].a[0] >= 0: return
        if x.k == 'num' and isinstance(x.a[0], int) and x.a[0] < 0: s.checks.append((n, d, num(-x.a[0]-1), num(-x.a[0]-1))); return
        lo, hi = s.ivl(i, x); s.checks.append((n, d, lo, hi))
    def ivl(s, i, x):
        """smallest and largest value of an index expression as expressions evaluated outside the kernel"""
        k, a = x.k, x.a; bi = lambda o, p, q: N('bin', o, p, q, ln=x.ln)
        if k == 'num': return x, x
        if k == 'var':
            if a[0] in s.rng:
                r = s.rng[a[0]]
                if r is None: raise No('index range')
                j, lo, hi, inc = r; l, h = s.ivl(j, lo)[0], s.ivl(j, hi)[1]; return l, h if inc else bi('-', h, num(1))
            if a[0] in s.loc: raise No('index variable')
            if F(i.ty.get(id(x))).k != 'i': raise No('index')
            return x, x
        if k == 'dim' or k == 'call' and a[0] == 'len' and a[1][0].k == 'var' and a[1][0].a[0] not in s.loc: return x, x
        if k == 'bin':
            o = a[0]; l = s.ivl(i, a[1])
            if o == '%': r = s.ivl(i, a[2]); return num(0), bi('-', r[1], num(1))
            r = s.ivl(i, a[2])
            if o == '+': return bi('+', l[0], r[0]), bi('+', l[1], r[1])
            if o == '-': return bi('-', l[0], r[1]), bi('-', l[1], r[0])
            if o in ('*', '//') and a[2].k == 'num' and a[2].a[0] > 0: return bi(o, l[0], a[2]), bi(o, l[1], a[2])
        raise No('index expression')

def ctype(g, e):
    c = C('i', 63); g.i.ty[id(e)] = c
    for x in e.a:
        if isinstance(x, N) and id(x) not in g.i.ty: ctype(g, x)
def work(g, e):
    """rough number of innermost iterations of an expression; unknown loop bounds count as large"""
    if e.k in ('comp', 'red', 'for'):
        gs, b = (e.a[1], e.a[2]) if e.k == 'red' else (e.a[0], e.a[1]); n = 1
        for x in gs:
            if x.k == 'if': continue
            z = g.dir.get(g.vkey(g.i, x.a[1].a[0])) if x.k == 'each' and x.a[1].k == 'var' else None; lo, hi = (g.ceval(g.i, x.a[1]), g.ceval(g.i, x.a[2])) if x.k == 'rng' else (1, z[0][0]) if z else (None, None); n *= max(hi-lo+1, 1) if lo is not None and hi is not None else 1 << 10 if x is not gs[0] else 1 << 16
        return n*work(g, b if isinstance(b, N) else N('body', b))
    w = 32 if e.k == 'while' or e.k == 'call' and id(e) in g.i.calls else 1
    for x in walk(e.a):
        if x is not e and x.k in ('comp', 'red', 'for'): w = max(w, work(g, x))
        elif x.k == 'while' or x.k == 'call' and id(x) in g.i.calls: w = max(w, 32)
    return w
def kernel(g, e, h=None, ptr=None, rec=None):
    """emit e as a kernel.  Returns a value, True (array filled), or None.  h: list handle, ptr: raw buffer of the result"""
    if g.o.small or g.o.vb < 16 or g.nokern or not rec and not any(n.k in ('while', 'red', 'redarr') for n in walk(e.a)) and not (e.k == 'comp' and any(n.k == 'bin' and n.a[0] == '%' for n in walk(e.a[1]))): return None
    if work(g, e) < 1 << 15 and not g.loops and not g.i.hot: return None              # runs once and is over in microseconds: not worth the code
    cv = Conv(g); t = g.ty(e)
    try:
        if e.k == 'red':
            if e.a[0] in ('any', 'all'): return None
            node = cv.ex(g.i, e); out = None
            if node[0] != 'red': return None
            if e.a[0] in ('min', 'max', 'argmin', 'argmax'):                       # empty ranges must be reported by the scalar path
                if any(x.k == 'if' for x in e.a[1]): return None
                for x in e.a[1]: lo, hi = cv.ivl(g.i, x.a[1])[1], cv.ivl(g.i, x.a[2])[0]; cv.checks.append((None, 0, num(0), N('bin', '-', hi, lo) if x.a[4] else N('bin', '-', N('bin', '-', hi, num(1)), lo)))
        else:
            if rec:
                cv.self = rec; gs = e.a[0]
                if len(gs) != 2 or any(x.k != 'rng' or x.a[3] is not None or x.a[1].k != 'num' or x.a[1].a[0] != 0 for x in gs): return None
                near = lambda q, v: 0 if q.k == 'var' and q.a[0] == v else 1 if q.k == 'bin' and q.a[0] == '-' and q.a[1].k == 'var' and q.a[1].a[0] == v and q.a[2].k == 'num' and q.a[2].a[0] == 1 else 9
                for n in walk(e.a[1]):
                    if n.k == 'idx' and n.a[0].k == 'var' and n.a[0].a[0] == rec and (len(n.a[1]) != 2 or tuple(near(q, x.a[0]) for q, x in zip(n.a[1], gs)) not in ((0, 1), (1, 0), (1, 1))): return None
                for x in gs: cv.checks.append((None, 0, num(0), x.a[2] if x.a[4] else N('bin', '-', x.a[2], num(1))))
            gs = cv.gens(g.i, e.a[0]); b = cv.body(g.i, e.a[0], e.a[1]); node = ('comp', gs, b); out = 'rec' if rec else '$out'
            if not rec: ec = F(t.a[0]); st, w, x = g.st(ec); cv.ar['$out'] = dict(dims=[None]*len(gs), ec=ec, dir=None, n='out', ty=('double', 64, False) if st == 'double' else (st, w*8, x == 'zext' and w < 4), ek='f' if ec.k == 'f' else 'i', lo=0 if ec.b < 63 else lanes.I64[0], hi=(1 << max(ec.b, 1))-1 if ec.b < 63 else lanes.I64[1])
            if not rec and st == 'float': return None
        main = [('expr', [node])]
        k = K(main, {}, g.o); k.setup(cv.sc, cv.ar, node, out); k.maytile = not g.notile
        if rec: k.last = {'$last': [1]}; k.uses = {'$last': sum(n == ('var', '$last') for n in lanes.walk(node))+1}
        if not k.profitable(): return None
        tl = {x[1] for x in k.dyntile}                            # blocked loops need at least 64 rows and columns
        for x, y in zip(e.a[0] if e.k == 'comp' else (), node[1] if node[0] == 'comp' else ()):
            if y[1] in tl: cv.checks.append((None, 0, num(0), N('bin', '-', N('bin', '-', x.a[2], x.a[1]), num(64))))
        k = K(main, {}, g.o); k.setup(cv.sc, cv.ar, node, out); k.maytile = not g.notile
        if rec: k.last = {'$last': [1]}; k.uses = {'$last': sum(n == ('var', '$last') for n in lanes.walk(node))+1}
        name = f'k.{len(g.kern)}'; text = k.gen(name)
    except (No, Err, RecursionError): return None
    # conditions that cannot be decided now are evaluated once before the kernel
    conds = []
    for n, d, lo, hi in cv.checks:
        a, b = g.ceval(g.i, lo), g.ceval(g.i, hi)
        if n is None:
            if b is not None:
                if b < 0: return None
                continue
            conds.append((None, d, None, hi)); continue
        z = cv.ar[n]['dims'][d]
        if a is not None and a < 0 or b is not None and z is not None and b >= z: return None
        if a is None or b is None or z is None: conds.append((n, d, lo if a is None else None, hi if b is None or z is None else None))
    if len(conds) > 24: return None
    vals, meta = [], {}
    for n, q in cv.sc.items(): v = g.getvar(n); vals.append(f'double {g.conv(v, C("f"))}' if q[0] == 'f' else f'i64 {g.i64(v)}')
    for n, q in cv.ar.items():
        if n == '$out':
            if ptr: p = ptr; dm = None
            else: p = g.addr(g.hdr(h, 0)); dm = [g.hlen(h)]+([g.op(f'zext i32 {g.hdr(h, 3)} to i64')] if len(q['dims']) == 2 else [])
            if dm is None: dm = [str(x) for x in g.dirdims]
        elif q['dir']: p = g.dirptr(q['dir']); dm = [str(x) for x in q['dims']]
        else:
            v = g.getvar(n)
            if v.k == 'S': p = g.op(f'getelementptr i8, ptr @H, i64 {g.op(f"and i64 {v.r}, 34359738367")}'); dm = [g.op(f'lshr i64 {v.r}, 35')]
            else: p = g.addr(g.hdr(v.r, 0)); dm = [g.hlen(v.r)]+([g.op(f'zext i32 {g.hdr(v.r, 3)} to i64')] if len(q['dims']) == 2 else [])
        meta[n] = dm; vals.append(f'ptr {p}'); vals += [f'i64 {x}' for x, z in zip(dm, q['dims']) if z is None]
    ok = None
    for n, d, lo, hi in conds:
        for x, f in ((lo, lambda r: f'icmp sge i64 {r}, 0'), (hi, (lambda r: f'icmp sge i64 {r}, 0') if n is None else (lambda r: f'icmp slt i64 {r}, {meta[n][d]}'))):
            if x is None: continue
            ctype(g, x); c = g.op(f(g.i64(g.ex(x)))); ok = c if ok is None else g.op(f'and i1 {ok}, {c}')
    base = len(g.md); g.md += [re.sub(r'!(\d+)', lambda m: f'!{int(m[1])+base}', l) for l in k.md]; g.kern.append(name)
    g.funs.append(re.sub(r'(?<=[ ,(])!(\d+)\b', lambda m: f'!{int(m[1])+base}', text))
    for l in k.glob:
        if l not in g.glob: g.glob.append(l)
    for l in k.decl: g.decl.setdefault(l[l.index('@')+1:l.index('(', l.index('@'))], l)
    if any('@rt_' in l for l in k.decl): g.heap = True
    call = f'call {g.o.cc} {k.ret} @{name}({", ".join(vals)})'
    if ok is None:
        if k.ret == 'void': g.e(call); return True
        r = g.op(call); return g.val(r, C('f')) if k.ret == 'double' else g.val(r, C('i', 63))
    A, B, E = g.lab(), g.lab(), g.lab(); g.e(f'br i1 {ok}, label %{A}, label %{B}, !prof !{g.likely()}'); g.lbl(A)
    if k.ret == 'void': g.e(call); g.jmp(E); g.lbl(B); g.fallback = E; return 'tiled' if tl and not rec else 'both'
    p = g.slot(k.ret); g.e(f'store {k.ret} {g.op(call)}, ptr {p}'); g.jmp(E); g.lbl(B); g.nokern += 1; v = g.rectable(e) if rec else g.red(e); g.nokern -= 1; c = C('f') if k.ret == 'double' else C('i', 63); g.e(f'store {k.ret} {g.conv(v, c)}, ptr {p}'); g.jmp(E); g.lbl(E); return g.val(g.op(f'load {k.ret}, ptr {p}'), c)
