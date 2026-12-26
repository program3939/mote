"""Lane engine: explicit SIMD code for numeric kernels (from Mote 1, now used per kernel by kernel.py).

Abstract interpretation (value ranges) and LLVM IR emission in one pass.

The generator is run repeatedly.  Every round recomputes the value range of every
variable; when nothing changes any more the text of the last round is the program.
"""
import struct
from parse import Err

def walk(e):
    """yield every tuple node in an AST fragment"""
    if isinstance(e, tuple):
        yield e
        for x in e:
            if isinstance(x, (tuple, list)): yield from walk(x)
    elif isinstance(e, list):
        for x in e: yield from walk(x)
def assigned(b):
    """names assigned by a statement list, not looking into pure quantifier bodies"""
    out = []
    for st in b:
        if st[0] == 'set': out += st[1]
        elif st[0] == 'while': out += assigned(st[2])
        elif st[0] == 'if': out += assigned(st[2])+assigned(st[3])
    return out


I64 = (-(1 << 63), (1 << 63) - 1)
FAST = 'reassoc nsz contract'       # only reductions may be reordered; everything else is exact IEEE

def width(lo, hi):
    for w in (8, 16, 32):
        if lo >= -(1 << (w-1)) and hi < (1 << (w-1)): return w
    return 64

def flt(x): return '0x%016X' % struct.unpack('<Q', struct.pack('<d', float(x)))[0]

class V:
    """a generated value. k: i int, b bool, f float, S string, A array, T table, 0 bottom"""
    __slots__ = 'k w r v lo hi c st base lin n arr'.split()
    def __init__(s, k, r=None, w=0, v=False, lo=0, hi=0, c=None, st=0, base=None, lin=None, n=None, arr=None):
        s.k, s.r, s.w, s.v, s.lo, s.hi, s.c, s.st, s.base, s.lin, s.n, s.arr = k, r, w, v, lo, hi, c, st, base, lin, n, arr

def const(x):
    if isinstance(x, float): return V('f', flt(x), 64, c=x)
    return V('i', str(x), width(x, x), lo=x, hi=x, c=x)

def cbool(b): return V('b', 'true' if b else 'false', 1, lo=int(b), hi=int(b), c=int(b))

class Arr:
    """array type facts, joined over all assignments"""
    def __init__(s): s.ek = '0'; s.lo = s.hi = 0; s.dims = None; s.bytes = False

class Gen:
    def __init__(s, main, rec, opt):
        s.main, s.rec, s.o = main, rec, opt
        s.vt = {}; s.arrs = {}; s.lane = {}; s.round = 0; s.changed = False
        nodes = list(walk(main)) + [n for _, b in rec.values() for n in walk(b)]
        th = {0, 1, -1, 127, -128, 255, 32767, -32768, 65535, (1 << 31)-1, -(1 << 31), I64[0], I64[1]}
        for n in nodes:
            if n[0] == 'num' and isinstance(n[1], int): th |= {n[1]-1, n[1], n[1]+1}
        s.th = sorted(t for t in th if I64[0] <= t <= I64[1])
        s.shared = {n[1] for _, b in rec.values() for n in walk(b) if n[0] == 'var'}
        s.nset = {}; s.mut = set(); s.sorted = set(); s.strided = set(); s.imut = set()
        def sets(b, loop):
            for st in b:
                if st[0] == 'set':
                    for n, e in zip(st[1], st[2] if len(st[2]) == len(st[1]) else st[2]*len(st[1])):
                        s.nset[n] = s.nset.get(n, 0) + 1
                        if loop and e[0] != 'num' and any(x == ('var', n) for x in walk(e)): s.mut.add(n)
                if st[0] == 'setix' and st[1][0] == 'var': s.imut.add(st[1][1])
                if st[0] == 'while': sets(st[2], True)
                if st[0] == 'for':
                    sets(st[2], True)
                    if st[1][-1][0] == 'rng' and st[1][-1][4] != ('num', 1):
                        s.strided |= {x[1][1] for x in st[2] if x[0] == 'setix' and x[1][0] == 'var' and x[3] is None}
                if st[0] == 'if': sets(st[2], loop); sets(st[3], loop)
        sets(main, False)
        for n in nodes:
            if n[0] == 'block': sets(n[1], True)
        s.nints = sum(n == ('stream', 'ints') for n in nodes)
        # arrays for which only the last element is ever read -> rolling evaluation
        s.last = {}
        for n in nodes:
            if n[0] == 'idx' and n[1][0] == 'var' and all(q[0] == 'num' and q[1] == -1 for q in n[2]): s.last.setdefault(n[1][1], []).append(n)
        s.uses = {}
        for n in nodes:
            if n[0] == 'var': s.uses[n[1]] = s.uses.get(n[1], 0) + 1

        # a sorted array of which only a few single positions are read is never sorted: select instead
        s.lazy = {st[1][0] for st in main if st[0] == 'set' and len(st[1]) == 1 and st[2][0][:2] == ('fn', 'sort') and s.nset[st[1][0]] == 1}
        for a in list(s.lazy):
            top = [n for st in main if st[0] in ('set', 'expr') for n in walk(st[2] if st[0] == 'set' else st[1])]
            ix = [n for n in top if n[0] == 'idx' and n[1] == ('var', a)]; ln = [n for n in nodes if n == ('fn', 'len', ('var', a))]
            deep = [n for q in nodes if q[0] in ('red', 'comp', 'block', 'while', 'for', 'if') for n in walk(q[1:]) if n == ('var', a)]
            if deep or len(ix) > 3 or len(ix)+len(ln) != s.uses.get(a, 0): s.lazy.discard(a)

    # ------------------------------------------------------------ driver
    def run(s):
        for s.round in range(90):
            s.changed = False
            txt = s.module()
            if not s.changed: return txt
        raise Err('internal: value ranges did not converge')

    def module(s):
        s.wv = {}; s.glob = []; s.gname = {}; s.decl = set(); s.funs = []; s.md = []; s.ngr = 0; s.big = []
        s.function('@mote_main', s.main, None)
        for k, (ps, body) in s.rec.items():
            n = len(list(walk(body))); s.copies = 1 if s.memoable(k, body, ps) or n > 150 else 3
            for s.copy in range(s.copies): s.function(f'@f.{k}' + (f'.{s.copy}' if s.copy else ''), body, k, ps)
        attr = f'attributes #0 = {{ nounwind "target-cpu"="{s.o.cpu}" "target-features"="{s.o.feat}" "prefer-vector-width"="{s.o.vb*8}" "min-legal-vector-width"="{s.o.vb*8}" }}'
        return '\n'.join([f'target triple = "{s.o.triple}"'] + s.glob + s.funs + sorted(s.decl) + [attr] + s.md) + '\n'

    def function(s, name, body, rec, ps=()):
        s.t = 0; s.alloc = {}; s.out = []; s.cur = {}; s.bind = {}; s.W = 0; s.mask = None; s.vecset = set()
        s.split = None; s.wraps = None; s.recur = None; s.minw = 8; s.group = None; s.isrec = rec; s.liveall = False; s.nofrz = set()
        s.insum = False; s.whilemask = False; s.fmain = rec is None; s.cursor = []
        s.blk = 'entry'
        if rec is None:
            for st in body: s.stmt(st, True)
            s.e('ret void'); sig = f'define void {name}() #0 {{'
        else:
            memo = s.memoable(rec, body, ps)
            pr = []
            for i, p in enumerate(ps):
                lo, hi = s.rng(p); w = max(32, width(lo, hi)); pr.append(f'i{w} %a{i}')
                s.store(p, V('i', f'%a{i}', w, lo=lo, hi=hi) if s.vt.get(p, ('0',))[0] != 'f' else V('f', f'%a{i}', 64))
                if s.vt.get(p, ('0',))[0] == 'f': pr[-1] = f'double %a{i}'
            if memo:
                n = len(ps); ety = '{' + ', '.join(['i64']*(n+1)) + '}'
                s.glob.append(f'@memo.{rec} = internal global [65536 x {ety}] zeroinitializer, align 64')
                xs = [s.cast(s.load(p), 64) for p in ps]; h = '0'
                for x in xs:
                    h = s.op(f'mul i64 {s.op(f"add i64 {h}, {x}")}, -7046029254386353131')
                    h = s.op(f'xor i64 {h}, {s.op(f"lshr i64 {h}, 32")}')
                sl = s.op(f'getelementptr {ety}, ptr @memo.{rec}, i64 {s.op(f"and i64 {h}, 65535")}')
                ok = 'true'; tags = [s.op(f'xor i64 {x}, {1 << 62}') for x in xs]
                for i, x in enumerate(tags):
                    q = s.op(f'load i64, ptr {s.op(f"getelementptr {ety}, ptr {sl}, i64 0, i32 {i}")}')
                    ok = s.op(f'and i1 {ok}, {s.op(f"icmp eq i64 {q}, {x}")}')
                hit, miss = s.lab(), s.lab(); s.br(ok, hit, miss); s.lbl(hit)
                rv = s.op(f'load i64, ptr {s.op(f"getelementptr {ety}, ptr {sl}, i64 0, i32 {n}")}')
                s.e(f'ret i64 {rv}'); s.lbl(miss)
            r = s.ex(body); s.join(('ret', rec), r); fk = s.vt.get(('ret', rec), ('i', 0, 0))[0]
            if fk == 'f': x = s.tof(r); rt = 'double'
            else: x = s.cast(r, 64); rt = 'i64'
            if memo and fk != 'f':
                for i, q in enumerate(tags + [x]): s.e(f'store i64 {q}, ptr {s.op(f"getelementptr {ety}, ptr {sl}, i64 0, i32 {i}")}')
            s.e(f'ret {rt} {x}'); sig = f'define internal {s.o.cc} {rt} {name}({", ".join(pr)}) {"alwaysinline " if s.copy else ""}#0 {{'
        al = [f'  {k} = alloca {t}, align {a}' for k, (t, a) in s.alloc.items()]
        s.funs.append('\n'.join([sig, 'start:'] + al + ['  br label %entry', 'entry:'] + s.out + ['}']))

    def memoable(s, f, body, ps):
        """pure recursion with overlapping subproblems: every self call steps the arguments by constants"""
        calls = [n for n in walk(body) if n[0] == 'call']
        if len(calls) < 2 or any(c[1] != f for c in calls): return False
        if any(n[0] == 'var' and n[1] in s.nset and n[1] in s.imut for n in walk(body)): return False
        def step(a): return a[0] == 'var' and a[1] in ps or a[0] == 'num' or (a[0] == 'bin' and a[1] in '+-' and a[2][0] == 'var' and a[2][1] in ps and (a[3][0] == 'num' or a[3][0] == 'var' and a[3][1] in ps)) or a[0] == 'idx'
        return all(step(a) for c in calls for a in c[2])

    # ------------------------------------------------------------ emission helpers
    def e(s, x): s.out.append('  ' + x)
    def op(s, x): s.t += 1; r = f'%t{s.t}'; s.out.append(f'  {r} = {x}'); return r
    def lab(s): s.t += 1; return f'L{s.t}'
    def lbl(s, l): s.out.append(l + ':'); s.blk = l
    def jmp(s, l, md=''): s.e(f'br label %{l}{md}')
    def br(s, c, a, b, md=''): s.e(f'br i1 {c}, label %{a}, label %{b}{md}')
    def call(s, ret, name, *args):
        s.decl.add(f'declare {ret} @{name}({", ".join(a.split(" ")[0] if not a.startswith("<") else a[:a.index(">")+1] for a in args)})')
        x = f'call {ret} @{name}({", ".join(args)})'
        return s.e(x) if ret == 'void' else s.op(x)
    def slot(s, name, ty, al=None):
        if name not in s.alloc: s.alloc[name] = (ty, al or (64 if ty[0] in '<[' else 8))
        return name
    def acc(s): return f', !llvm.access.group !{s.group}' if s.group is not None else ''
    def vty(s, t, v): return f'<{s.W} x {t}>' if v else t
    def dry(s, f):
        sv = (list(s.out), dict(s.alloc), s.t, dict(s.cur), set(s.vecset), s.blk, dict(s.bind)); r = f()
        s.out, s.alloc, s.t, s.cur, s.vecset, s.blk, s.bind = sv; return r

    # ------------------------------------------------------------ ranges
    def rng(s, n):
        t = s.vt.get(n)
        return s.cur.get(n, (t[1], t[2])) if t and t[0] == 'i' else (0, 0)
    def widen(s, lo, hi):
        if s.round >= 3:
            lo = max((t for t in s.th if t <= lo), default=I64[0]); hi = min((t for t in s.th if t >= hi), default=I64[1])
        return lo, hi
    def join(s, n, v):
        if v.k == '0': return
        k = 'f' if v.k == 'f' else 'i'; o = s.vt.get(n)
        if o is None: nw = (k, v.lo, v.hi) if k == 'i' else ('f', 0, 0)
        elif 'f' in (k, o[0]): nw = ('f', 0, 0)
        elif v.lo < o[1] or v.hi > o[2]: nw = ('i', *s.widen(min(v.lo, o[1]), max(v.hi, o[2])))
        else: return
        if nw != o: s.vt[n] = nw; s.changed = True
    def note(s, key, val):
        if s.lane.get(key) != val: s.lane[key] = val; s.changed = True

    # ------------------------------------------------------------ value coercion
    def iota(s, w, st=1, off=0): return '<' + ', '.join(f'i{w} {off+st*i}' for i in range(s.W)) + '>'
    def splat(s, ty, r):
        a = s.op(f'insertelement <{s.W} x {ty}> poison, {ty} {r}, i64 0')
        return s.op(f'shufflevector <{s.W} x {ty}> {a}, <{s.W} x {ty}> poison, <{s.W} x i32> zeroinitializer')
    def seen(s, w):
        if s.W: s.maxw = max(s.maxw, w)
    def cast(s, v, w, vec=None):
        """reference to integer value v at width w (vector if vec)"""
        vec = v.v if vec is None else vec
        if v.k == '0': return 'zeroinitializer' if vec else '0'
        if v.k == 'f':
            r = s.fv(v, vec); t = s.vty('double', vec); return s.op(f'fptosi {t} {r} to {s.vty(f"i{w}", vec)}')
        if v.c is not None:
            return str(int(v.c)) if not vec else '<' + ', '.join([f'i{w} {int(v.c)}']*s.W) + '>'
        if v.st:
            b = s.cast(v.base, w); return s.op(f'add <{s.W} x i{w}> {s.splat(f"i{w}", b)}, {s.iota(w, v.st)}')
        r = v.r
        if v.k == 'b': r = s.op(f'zext {s.vty("i1", v.v)} {r} to {s.vty(f"i{w}", v.v)}')
        elif v.w != w:
            o = 'trunc' if v.w > w else ('zext' if v.lo >= 0 else 'sext')
            r = s.op(f'{o} {s.vty(f"i{v.w}", v.v)} {r} to {s.vty(f"i{w}", v.v)}')
        return s.splat(f'i{w}', r) if vec and not v.v else r
    def fv(s, v, vec):
        if v.k == 'f' and v.c is not None and vec: return '<' + ', '.join([f'double {v.r}']*s.W) + '>'
        return s.splat('double', v.r) if vec and not v.v else v.r
    def tof(s, v, vec=None):
        vec = v.v if vec is None else vec
        if v.k == 'f': return s.fv(v, vec)
        if v.k == '0': return 'zeroinitializer' if vec else flt(0)
        if v.c is not None: return s.fv(const(float(v.c)), vec)
        if v.v: s.seen(64)
        w = max(32, width(v.lo, v.hi)) if not (v.v and v.w == 64 and s.o.vb == 64) else 64
        r = s.op(f'sitofp {s.vty(f"i{w}", v.v)} {s.cast(v, w)} to {s.vty("double", v.v)}')
        return s.splat('double', r) if vec and not v.v else r
    def tob(s, v, vec=None):
        """i1 reference (truthiness)"""
        vec = v.v if vec is None else vec
        if v.k == '0': r, c = None, 0
        elif v.k == 'f' and v.c is None: r, c = s.op(f'fcmp une {s.vty("double", v.v)} {v.r}, zeroinitializer' if v.v else f'fcmp une double {v.r}, {flt(0)}'), None
        elif v.c is not None: r, c = None, int(bool(v.c))
        elif v.k == 'b': r, c = v.r, None
        elif v.lo > 0 or v.hi < 0: r, c = None, 1
        else: w = v.w or 64; r, c = s.op(f'icmp ne {s.vty(f"i{w}", v.v)} {s.cast(v, w)}, {"zeroinitializer" if v.v else 0}'), None
        if c is not None: return ('<' + ', '.join([f'i1 {c}']*s.W) + '>') if vec else ('true' if c else 'false')
        return s.splat('i1', r) if vec and not v.v else r
    def boolv(s, v):
        if v.k == '0': return cbool(False)
        if v.c is not None or v.k == 'i' and (v.lo > 0 or v.hi < 0): return cbool(v.c is None or bool(v.c))
        return v if v.k == 'b' else V('b', s.tob(v), 1, v.v, 0, 1)

    # ------------------------------------------------------------ variables
    def sty(s, n, vec):
        t = s.vt.get(n, ('i', 0, 0))
        if t[0] == 'f': return 'double', 64
        w = width(t[1], t[2]); w = max(w, s.lw if vec else 32); return f'i{w}', w
    def var_ptr(s, n, vec):
        ty, w = s.sty(n, vec)
        if vec: return s.slot(f'%v.{n}', s.vty(ty, True)), ty, w
        if n in s.shared and n in s.nset and s.fmain or n in s.shared and not s.fmain and n not in s.params():
            if n not in s.gname: s.gname[n] = 1; s.glob.append(f'@g.{n} = internal global {ty} 0' if ty != 'double' else f'@g.{n} = internal global double 0.0')
            return f'@g.{n}', ty, w
        return s.slot(f'%s.{n}', ty), ty, w
    def params(s):
        if s.isrec is None: return ()
        ps, b = s.rec[s.isrec]; return set(ps) | {a for n in walk(b) if n[0] == 'set' for a in n[1]} | {g[1] for n in walk(b) if n[0] in ('rng', 'each') for g in [n]}
    def store(s, n, v, hold=False):
        if v.k in 'ST': raise Err('strings and tables cannot be stored in variables yet')
        s.join(n, v); vec = bool(s.W)
        first = n not in s.vecset
        p, ty, w = s.var_ptr(n, vec)
        if vec: s.vecset.add(n)
        r = s.tof(v, vec) if ty == 'double' else s.cast(v, w, vec); T = s.vty(ty, vec)
        if vec and s.mask and (not first or s.whilemask) and n not in s.nofrz:
            r = s.op(f'select <{s.W} x i1> {s.mask}, {T} {r}, {T} {s.op(f"load {T}, ptr {p}")}')
            s.cur.pop(n, None)
        elif v.k in 'ib' and s.vt[n][0] == 'i': s.cur[n] = (v.lo, v.hi)
        s.e(f'store {T} {r}, ptr {p}')
    def load(s, n):
        if n in s.bind: return s.bind[n]
        if n in s.arrs: return V('A', arr=n)
        if n not in s.vt: return V('0')
        vec = n in s.vecset; p, ty, w = s.var_ptr(n, vec)
        lo, hi = s.rng(n)
        if ty != 'double' and lo == hi and not s.o.check: return const(lo)
        r = s.op(f'load {s.vty(ty, vec)}, ptr {p}')
        if vec: s.seen(w if ty == 'double' else width(lo, hi))
        return V('f', r, 64, vec) if ty == 'double' else V('i', r, w, vec, lo, hi)

    # ------------------------------------------------------------ arithmetic
    def ew(s, vec, *iv):
        w = max(width(lo, hi) for lo, hi in iv)
        if vec: w = max(w, s.lw); s.seen(max(width(lo, hi) for lo, hi in iv))
        else: w = max(w, 32)                     # narrow types only pay off inside vectors
        return w
    def arith(s, o, a, b, want=8, fast=''):
        if a.k == '0' or b.k == '0': return V('0')
        if a.k in 'AST' or b.k in 'AST': raise Err(f'operator {o} needs numbers')
        vec = a.v or b.v
        if o == '**': return s.power(a, b)
        if o == '/' or 'f' in (a.k, b.k):
            if a.c is not None and b.c is not None and not (o in ('/', '//', '%') and b.c == 0):
                x, y = float(a.c), float(b.c)
                r = {'+': x+y, '-': x-y, '*': x*y}.get(o) if o in '+-*' else x/y if o == '/' else x//y if o == '//' else x % y
                return const(float(r))
            x, y = s.tof(a, vec), s.tof(b, vec); T = s.vty('double', vec); fm = {'*': 'contract', '/': 'arcp' if s.insum else ''}.get(o, fast)
            if vec: s.seen(64)
            if o == '/' and vec and s.insum and s.o.vb == 64 and s.W % 8 == 0 and b.k == 'i' and (b.lo > 0 or b.hi < 0): return V('f', s.fdiv8(x, y), 64, vec)
            if o in '+-*/' and o != '//': return V('f', s.op(f'{dict(zip("+-*/", ("fadd","fsub","fmul","fdiv")))[o]} {fm} {T} {x}, {y}'), 64, vec)
            q = s.op(f'fdiv {T} {x}, {y}'); q = s.intr('floor', q, vec)
            if o == '//': return V('f', q, 64, vec)
            if o == '%': return V('f', s.op(f'fsub {T} {x}, {s.op(f"fmul {T} {q}, {y}")}'), 64, vec)
            raise Err(f'operator {o} needs integers')
        A, B = (a.lo, a.hi), (b.lo, b.hi)
        if a.c is not None and b.c is not None:
            x, y = int(a.c), int(b.c)
            if o in ('//', '%') and y == 0: raise Err('division by zero')
            if o in ('<<', '>>') and not 0 <= y < 64: raise Err('shift count')
            r = {'+': lambda: x+y, '-': lambda: x-y, '*': lambda: x*y, '//': lambda: x//y, '%': lambda: x % y, '&': lambda: x & y,
                 '|': lambda: x | y, '^': lambda: x ^ y, '<<': lambda: x << y, '>>': lambda: x >> y}[o]()
            r = (r + (1 << 63)) % (1 << 64) - (1 << 63); return const(r)
        def fin(lo, hi):
            return (lo, hi, True) if lo >= I64[0] and hi <= I64[1] else (*I64, False)
        def emit(ins, lo, hi, nsw=False, w=None):
            if lo == hi: return const(lo)
            w = max(w or s.ew(vec, A, B, (lo, hi)), want if not vec else 8); 
            r = s.op(f'{ins}{" nsw" if nsw else ""} {s.vty(f"i{w}", vec)} {s.cast(a, w, vec)}, {s.cast(b, w, vec)}')
            return V('i', r, w, vec, lo, hi)
        if o in ('+', '-'):
            lo, hi, ok = fin(a.lo+b.lo, a.hi+b.hi) if o == '+' else fin(a.lo-b.hi, a.hi-b.lo)
            if a.st and not b.v or b.st and not a.v and (not a.v or not b.v):           # lane-linear
                x = a.base if a.st else a; y = b.base if b.st else b
                return V('i', None, 0, True, lo, hi, st=a.st or (b.st if o == '+' else -b.st), base=s.arith(o, x, y, 64))
            r = emit('add' if o == '+' else 'sub', lo, hi, ok)
            if a.lin and not b.lin: r.lin = (a.lin[0], a.lin[1]+(b.lo if o == '+' else -b.hi), a.lin[2]+(b.hi if o == '+' else -b.lo))
            elif b.lin and not a.lin and o == '+': r.lin = (b.lin[0], b.lin[1]+a.lo, b.lin[2]+a.hi)
            return r
        if o == '*':
            c = [a.lo*b.lo, a.lo*b.hi, a.hi*b.lo, a.hi*b.hi]; lo, hi, ok = fin(min(c), max(c))
            if a is b or a.r is not None and a.r == b.r: lo = max(lo, 0) if ok else lo
            if vec and s.lw == 64 and width(*A) <= 32 and width(*B) <= 32:              # 32x32 -> 64 multiply
                def sx(v):
                    r = s.cast(v, 64, vec)
                    if v.c is not None: return r
                    T = s.vty('i64', vec); sh = '<' + ', '.join(['i64 32']*s.W) + '>'
                    return s.op(f'ashr {T} {s.op(f"shl {T} {r}, {sh}")}, {sh}')
                s.seen(width(lo, hi)); return V('i', s.op(f'mul nsw {s.vty("i64", vec)} {sx(a)}, {sx(b)}'), 64, vec, lo, hi)
            return emit('mul', lo, hi, ok)
        if o in ('//', '%'):
            if b.c is not None and b.c > 0 and b.c & (b.c-1) == 0:
                k = int(b.c).bit_length()-1
                if o == '//': b = const(k); B = (k, k); return emit('ashr', a.lo >> k, a.hi >> k)
                if a.lo >= 0 and a.hi < b.c: return a
                m = int(b.c)-1; b = const(m); B = (m, m); return emit('and', 0, m)
            if o == '%' and s.wraps is not None and a.lin and a.lin[0] == s.wraps[0] and b.c == s.wraps[3]:
                s.wraps[1] = max(s.wraps[1], -a.lin[1]); s.wraps[2] = max(s.wraps[2], a.lin[2])
            if o == '%' and a.lo >= 0 and a.hi < b.lo: return a
            if o == '%' and b.c is not None and a.lo >= -b.c and a.hi < 2*b.c:          # wraps at most once
                r = a
                if a.hi >= b.c: r = s.sel(s.cmp('>=', r, b), s.arith('-', r, b), r)
                if a.lo < 0: r = s.sel(s.cmp('<', a, const(0)), s.arith('+', a, b), r)
                return r if r.st else V('i', r.r, r.w, r.v, 0, b.c-1)
            lo, hi = (0, max(b.hi-1, 0)) if b.lo >= 0 else I64
            if o == '//':
                if b.lo > 0: lo, hi = min(a.lo//b.lo, a.lo//b.hi), max(a.hi//b.lo, a.hi//b.hi)
                elif b.lo >= 0: lo, hi = min(a.lo, 0), max(a.hi, 0)
                else: lo, hi = I64
            elif a.lo >= 0: hi = min(hi, a.hi) if b.lo >= 0 else hi
            if vec and s.lw <= 32 and max(map(abs, A+B)) <= 1 << 24 and not (b.c is not None and a.lo >= 0):
                F, I = f'<{s.W} x float>', f'<{s.W} x i32>'; s.seen(32)                 # quotient via f32, remainder exact by fma, then one correction step
                xi, yi = s.cast(a, 32, True), s.cast(b, 32, True); x, y = s.op(f'sitofp {I} {xi} to {F}'), s.op(f'sitofp {I} {yi} to {F}')
                q = s.call(F, f'llvm.floor.v{s.W}f32', f'{F} {s.op(f"fdiv {F} {x}, {y}")}'); nq = s.op(f'fneg {F} {q}')
                r = s.op(f'fptosi {F} {s.call(F, f"llvm.fma.v{s.W}f32", f"{F} {nq}", f"{F} {y}", f"{F} {x}")} to {I}')
                bad = s.op(f'and <{s.W} x i1> {s.op(f"icmp ne {I} {r}, zeroinitializer")}, {s.op(f"icmp slt {I} {s.op(f"xor {I} {r}, {yi}")}, zeroinitializer")}')
                if o == '%': return V('i', s.op(f'select <{s.W} x i1> {bad}, {I} {s.op(f"add {I} {r}, {yi}")}, {I} {r}'), 32, True, lo, hi)
                return V('i', s.op(f'add {I} {s.op(f"fptosi {F} {q} to {I}")}, {s.op(f"sext <{s.W} x i1> {bad} to {I}")}'), 32, True, lo, hi)
            if vec and width(*A) <= 32 and width(*B) <= 32 and not (b.c is not None and a.lo >= 0):
                T = s.vty('double', True); s.seen(64)                                   # SIMD division via doubles, exact for 32 bit
                x, y = s.tof(a, True), s.tof(b, True); q = s.intr('floor', s.op(f'fdiv {T} {x}, {y}'), True)
                if o == '%': q = s.op(f'fsub {T} {x}, {s.op(f"fmul {T} {q}, {y}")}')
                w = s.ew(True, (lo, hi), (0, 0)); w = max(w, 32)
                return V('i', s.op(f'fptosi {T} {q} to <{s.W} x i{w}>'), w, True, lo, hi)
            if a.lo >= 0 and b.lo >= 0: return emit('udiv' if o == '//' else 'urem', lo, hi)
            w = s.ew(vec, A, B, (lo, hi)); T = s.vty(f'i{w}', vec); x, y = s.cast(a, w, vec), s.cast(b, w, vec)
            m = s.op(f'srem {T} {x}, {y}'); z = 'zeroinitializer' if vec else '0'
            ng = s.op(f'and {s.vty("i1", vec)} {s.op(f"icmp ne {T} {m}, {z}")}, {s.op(f"icmp slt {T} {s.op(f"xor {T} {m}, {y}")}, {z}")}')
            if o == '%': r = s.op(f'select {s.vty("i1", vec)} {ng}, {T} {s.op(f"add {T} {m}, {y}")}, {T} {m}')
            else: r = s.op(f'add {T} {s.op(f"sdiv {T} {x}, {y}")}, {s.op(f"sext {s.vty("i1", vec)} {ng} to {T}")}')
            return V('i', r, w, vec, lo, hi)
        if o == '&':
            if a.k == b.k == 'b': return V('b', s.op(f'and {s.vty("i1", vec)} {s.tob(a, vec)}, {s.tob(b, vec)}'), 1, vec, 0, 1)
            p = [x.hi for x in (a, b) if x.lo >= 0]
            return emit('and', 0 if p else min(a.lo, b.lo, -(1 << max(0, -min(a.lo, b.lo)-1).bit_length())), min(p) if p else max(a.hi, b.hi))
        if o in '|^':
            if a.lo >= 0 and b.lo >= 0: lo, hi = 0, (1 << max(a.hi, b.hi).bit_length())-1
            else: n = max((-x.lo-1 if x.lo < 0 else 0).bit_length() for x in (a, b)); n = max(n, a.hi.bit_length() if a.hi > 0 else 0, b.hi.bit_length() if b.hi > 0 else 0); lo, hi = -(1 << n), (1 << n)-1
            return emit('or' if o == '|' else 'xor', lo, hi)
        if o == '<<':
            if 0 <= b.lo and b.hi < 64: lo, hi, ok = fin(min(a.lo << b.lo, a.lo << b.hi), max(a.hi << b.lo, a.hi << b.hi))
            else: lo, hi = I64
            return emit('shl', lo, hi)
        if o == '>>':
            if 0 <= b.lo and b.hi < 64: lo, hi = min(a.lo >> b.lo, a.lo >> b.hi), max(a.hi >> b.lo, a.hi >> b.hi)
            else: lo, hi = min(a.lo, 0), max(a.hi, 0)
            return emit('ashr', lo, hi, w=s.ew(vec, A, B, (lo, hi)))
        raise Err(f'operator {o}')

    def fdiv8(s, x, y):
        """pipelined x/y for a proven non-zero integer divisor inside a sum: estimate, cubic refinement, residual correction"""
        n = s.W//8; Z = '<8 x double>'; T = f'<{s.W} x double>'; one = s.fv(const(1.0), True)
        cut = lambda v, i: v if n == 1 else s.op(f'shufflevector {T} {v}, {T} poison, <8 x i32> <{", ".join(f"i32 {8*i+j}" for j in range(8))}>')
        ps = [s.call(Z, 'llvm.x86.avx512.rcp14.pd.512', f'{Z} {cut(y, i)}', f'{Z} zeroinitializer', 'i8 -1') for i in range(n)]; w = 8
        while len(ps) > 1:
            ps = [s.op(f'shufflevector <{w} x double> {ps[i]}, <{w} x double> {ps[i+1]}, <{2*w} x i32> <{", ".join(f"i32 {j}" for j in range(2*w))}>') for i in range(0, len(ps), 2)]; w *= 2
        fma = lambda a, b, c: s.call(T, f'llvm.fma.v{s.W}f64', f'{T} {a}', f'{T} {b}', f'{T} {c}'); neg = lambda a: s.op(f'fneg {T} {a}')
        r = ps[0]; e = fma(neg(y), r, one); r = fma(r, fma(e, e, e), r); q = s.op(f'fmul {T} {x}, {r}'); return fma(fma(neg(q), y, x), r, q)
    def power(s, a, b):
        if b.c is None: raise Err('exponent must be a constant')
        if b.c == 0.5: return V('f', s.intr('sqrt', s.tof(a), a.v), 64, a.v)
        if b.c != int(b.c): raise Err('exponent must be an integer or .5')
        n = int(b.c); inv = n < 0; n = abs(n); r = None; q = a
        if a.c is not None: return const(a.c ** int(b.c))
        while n:
            if n & 1: r = q if r is None else s.arith('*', r, q)
            n >>= 1
            if n: q = s.arith('*', q, q)
        r = r or const(1)
        return s.arith('/', const(1.0), r) if inv else r
    def intr(s, f, x, vec):
        T = s.vty('double', vec); sfx = f'v{s.W}f64' if vec else 'f64'
        return s.call(T, f'llvm.{f}.{sfx}', f'{T} {x}')
    def cmp(s, o, a, b):
        if a.k == '0' or b.k == '0': return cbool(False)
        vec = a.v or b.v
        if 'f' in (a.k, b.k):
            if a.c is not None and b.c is not None: return cbool(eval(f'a.c {o} b.c'))
            if vec: s.seen(64)
            f = {'==': 'oeq', '!=': 'une', '<': 'olt', '<=': 'ole', '>': 'ogt', '>=': 'oge'}[o]
            return V('b', s.op(f'fcmp {f} {s.vty("double", vec)} {s.tof(a, vec)}, {s.tof(b, vec)}'), 1, vec, 0, 1)
        d = {'<': (a.hi < b.lo, a.lo >= b.hi), '<=': (a.hi <= b.lo, a.lo > b.hi), '>': (a.lo > b.hi, a.hi <= b.lo), '>=': (a.lo >= b.hi, a.hi < b.lo),
             '==': (a.lo == a.hi == b.lo == b.hi, a.hi < b.lo or a.lo > b.hi), '!=': (a.hi < b.lo or a.lo > b.hi, a.lo == a.hi == b.lo == b.hi)}[o]
        if d[0]: return cbool(True)
        if d[1]: return cbool(False)
        w = s.ew(vec, (a.lo, a.hi), (b.lo, b.hi)); f = {'==': 'eq', '!=': 'ne', '<': 'slt', '<=': 'sle', '>': 'sgt', '>=': 'sge'}[o]
        return V('b', s.op(f'icmp {f} {s.vty(f"i{w}", vec)} {s.cast(a, w, vec)}, {s.cast(b, w, vec)}'), 1, vec, 0, 1)
    def sel(s, c, a, b, fast=''):
        if c.c is not None: return a if c.c else b
        if a.k == '0': return b
        if b.k == '0': return a
        vec = c.v or a.v or b.v; C = f'{s.vty("i1", c.v)} {c.r}'
        if 'f' in (a.k, b.k): T = s.vty('double', vec); return V('f', s.op(f'select {fast} {C}, {T} {s.tof(a, vec)}, {T} {s.tof(b, vec)}'), 64, vec)
        if a.k == b.k == 'b': T = s.vty('i1', vec); return V('b', s.op(f'select {C}, {T} {s.tob(a, vec)}, {T} {s.tob(b, vec)}'), 1, vec, 0, 1)
        lo, hi = min(a.lo, b.lo), max(a.hi, b.hi); w = s.ew(vec, (lo, hi)); T = s.vty(f'i{w}', vec)
        return V('i', s.op(f'select {C}, {T} {s.cast(a, w, vec)}, {T} {s.cast(b, w, vec)}'), w, vec, lo, hi)
    def minmax(s, k, a, b):
        if a.k == '0': return b
        if b.k == '0': return a
        f = 'f' in (a.k, b.k); vec = a.v or b.v
        if f:
            T = s.vty('double', vec); x, y = s.tof(a, vec), s.tof(b, vec)
            c = s.op(f'fcmp nnan nsz {"ogt" if k == "max" else "olt"} {T} {x}, {y}')
            return V('f', s.op(f'select nnan nsz {s.vty("i1", vec)} {c}, {T} {x}, {T} {y}'), 64, vec)
        lo, hi = (max(a.lo, b.lo), max(a.hi, b.hi)) if k == 'max' else (min(a.lo, b.lo), min(a.hi, b.hi))
        if a.lo >= b.hi and (a.v or not b.v): return a if k == 'max' else b if b.v == vec or not vec else s.sel(cbool(False), a, b)
        if b.lo >= a.hi and (b.v or not a.v): return b if k == 'max' else a if a.v == vec or not vec else s.sel(cbool(True), a, b)
        w = s.ew(vec, (a.lo, a.hi), (b.lo, b.hi)); T = s.vty(f'i{w}', vec); n = f'llvm.s{k}.' + (f'v{s.W}i{w}' if vec else f'i{w}')
        return V('i', s.call(T, n, f'{T} {s.cast(a, w, vec)}', f'{T} {s.cast(b, w, vec)}'), w, vec, lo, hi)
    def land(s, m, c):
        """mask and condition, safe when c is computed from finished lanes"""
        if m is None: return c
        return s.op(f'select <{s.W} x i1> {m}, <{s.W} x i1> {c}, <{s.W} x i1> zeroinitializer')

    # ------------------------------------------------------------ flow facts
    def facts(s, c, pos=True):
        if c[0] == 'un' and c[1] == 'not': return s.facts(c[2], not pos)
        if c[0] == 'bin' and c[1] == ('and' if pos else 'or'): s.facts(c[2], pos); s.facts(c[3], pos); return
        def lim(n, lo, hi):
            if s.vt.get(n, ('0',))[0] == 'i' and n not in s.bind: a, b = s.rng(n); lo, hi = max(a, lo), min(b, hi); s.cur[n] = (lo, max(hi, lo))
            elif n in s.bind and s.bind[n].k == 'i' and s.bind[n].c is None:
                b = s.bind[n]; q = V(b.k, b.r, b.w, b.v, b.lo, b.hi, b.c, b.st, b.base, b.lin); q.lo, q.hi = max(b.lo, lo), min(b.hi, hi); q.hi = max(q.lo, q.hi); s.bind[n] = q
        if c[0] == 'var' and pos and c[1] not in s.arrs:
            v = s.dry(lambda: s.load(c[1]))
            if v.k == 'i' and v.lo == 0: lim(c[1], 1, I64[1])
        if c[0] == 'bin' and c[1] in ('<', '<=', '>', '>=', '==', '!='):
            o = c[1] if pos else {'<': '>=', '<=': '>', '>': '<=', '>=': '<', '==': '!=', '!=': '=='}[c[1]]
            for x, y, o in ((c[2], c[3], o), (c[3], c[2], {'<': '>', '>': '<', '<=': '>=', '>=': '<='}.get(o, o))):
                if x[0] != 'var' or x[1] in s.arrs: continue
                v = s.dry(lambda: s.ex(y))
                if v.k not in 'ib': continue
                if o == '<': lim(x[1], I64[0], v.hi-1)
                if o == '<=': lim(x[1], I64[0], v.hi)
                if o == '>': lim(x[1], v.lo+1, I64[1])
                if o == '>=': lim(x[1], v.lo, I64[1])
                if o == '==': lim(x[1], v.lo, v.hi)
                if o == '!=' and v.c is not None:
                    w = s.dry(lambda: s.load(x[1]))
                    if w.k == 'i' and w.lo == v.c: lim(x[1], v.c+1, I64[1])
                    elif w.k == 'i' and w.hi == v.c: lim(x[1], I64[0], v.c-1)

    # ------------------------------------------------------------ expressions
    def ex(s, x, want=8):
        k = x[0]
        if k == 'num': return const(x[1])
        if k == 'var': return s.load(x[1])
        if k == 'str':
            n = f'@str.{len(s.glob)}'; b = ''.join(f'\\{c:02X}' for c in x[1])
            s.glob.append(f'{n} = private unnamed_addr constant [{len(x[1])} x i8] c"{b}"'); return V('S', n, n=len(x[1]))
        if k == 'bin':
            o = x[1]
            if o in ('and', 'or'): return s.logic(o, x[2], x[3])
            sub = want if o in '+-*' else 8
            a, b = s.ex(x[2], sub), s.ex(x[3], sub)
            return s.cmp(o, a, b) if o in ('==', '!=', '<', '<=', '>', '>=') else s.arith(o, a, b, want)
        if k == 'un':
            v = s.ex(x[2])
            if x[1] == '-': return s.arith('-', const(0), v) if v.k != 'f' else s.arith('*', const(-1.0), v)
            if x[1] == '~': return s.arith('^', v, const(-1))
            v = s.boolv(v)
            if v.c is not None: return cbool(not v.c)
            T = s.vty('i1', v.v); return V('b', s.op(f'xor {T} {v.r}, {s.tob(cbool(True), v.v)}'), 1, v.v, 0, 1)
        if k == 'cond': return s.condx(x)
        if k == 'nary':
            r = s.ex(x[2][0])
            for y in x[2][1:]:
                b = s.ex(y); r = s.minmax(x[1], r, b) if x[1] in ('min', 'max') else s.arith('+' if x[1] == 'sum' else '*', r, b)
            return r
        if k == 'fn': return s.fn(x[1], x[2])
        if k == 'dim': return s.dim(x[1][1], x[2])
        if k == 'bound':
            if x[2] and s.W and s.lw <= 32 and x[1][0] == 'fn' and x[1][1] == 'sqrt':        # exact integer square root in f32 lanes
                v = s.ex(x[1][2])
                if v.v and v.k == 'i' and 0 <= v.lo and v.hi <= 1 << 24:
                    F, I = f'<{s.W} x float>', f'<{s.W} x i32>'; s.seen(32); r = s.cast(v, 32)
                    h = s.op(f'fptosi {F} {s.call(F, f"llvm.sqrt.v{s.W}f32", f"{F} {s.op(f"sitofp {I} {r} to {F}")}")} to {I}')
                    c = s.op(f'icmp sgt {I} {s.op(f"mul {I} {h}, {h}")}, {r}')
                    return V('i', s.op(f'add {I} {h}, {s.op(f"sext <{s.W} x i1> {c} to {I}")}'), 32, True, 0, int(v.hi**.5)+1)
            v = s.ex(x[1])
            if v.k != 'f': return v
            f = s.intr('floor' if x[2] else 'ceil', s.tof(v), v.v); q = s.dry(lambda: s.fbound(x[1]))
            if v.v: s.seen(64)
            return V('i', s.op(f'fptosi {s.vty("double", v.v)} {f} to {s.vty("i64", v.v)}'), 64, v.v, *q)
        if k == 'block':
            sv = dict(s.cur); lv = s.liveall
            s.stmts(x[1][:-1], x[1][-1]); r = s.ex(x[1][-1][1][0], want)
            asg = set(assigned(x[1])); s.cur = {a: b for a, b in sv.items() if a not in asg}; s.liveall = lv
            return r
        if k == 'red': return s.red(x)
        if k == 'idx': return s.index(x)
        if k == 'call':
            ps, _ = s.rec[x[1]]; a = []
            if s.W: raise Err('recursive call inside a parallel block')
            for p, y in zip(ps, x[2]):
                v = s.ex(y); s.join(p, v); t, lo, hi = s.vt.get(p, ('i', 0, 0))
                a.append(f'double {s.tof(v)}' if t == 'f' else (lambda w: f'i{w} {s.cast(v, w)}')(max(32, width(lo, hi))))
            t = s.vt.get(('ret', x[1]))
            r = s.op(f'call {s.o.cc} {"double" if t and t[0] == "f" else "i64"} @f.{x[1]}{s.callee(x[1])}({", ".join(a)})')
            return V('0') if t is None else V('f', r, 64) if t[0] == 'f' else V('i', r, 64, lo=t[1], hi=t[2])
        if k in ('comp', 'lit', 'slice', 'stream'): return s.arrx(x)
        raise Err(f'cannot generate {k}')

    def callee(s, f):
        return '' if s.isrec != f or (s.copy+1) % s.copies == 0 else f'.{s.copy+1}'
    def fbound(s, x):
        if x[0] == 'fn' and x[1] == 'sqrt' or x[0] == 'bin' and x[1] == '**' and x[3] == ('num', 0.5):
            v = s.ex(x[2])
            if v.k in 'ib' and v.lo >= 0: return (0, int(v.hi**.5)+1)
        if x[0] == 'bin' and x[1] == '/':
            a, b = s.ex(x[2]), s.ex(x[3])
            if a.k in 'ib' and b.k in 'ib' and a.lo >= 0 and b.lo > 0: return (a.lo//b.hi, a.hi//b.lo+1)
        return I64

    def simple(s, x):
        return not any(n[0] in ('idx', 'call', 'red', 'block', 'fn') and n[1] != 'sqrt' or n[0] == 'bin' and n[1] in ('//', '%') and n[3][0] != 'num' for n in walk(x))

    def logic(s, o, l, r):
        a = s.boolv(s.ex(l))
        if a.c is not None: return s.boolv(s.ex(r)) if a.c == (o == 'and') else a
        sv = dict(s.cur); sb = dict(s.bind); s.facts(l, o == 'and')
        if a.v or s.W:
            m = s.mask; c = s.tob(a, True)
            if not s.simple(r): s.mask = s.land(m, c if o == 'and' else s.op(f'xor <{s.W} x i1> {c}, {s.tob(cbool(True), True)}'))
            b = s.boolv(s.ex(r)); s.mask = m; s.cur = sv; s.bind = sb; d = s.tob(b, True); T = f'<{s.W} x i1>'
            z = s.tob(cbool(o != 'and'), True)
            return V('b', s.op(f'select {T} {c}, {T} {d if o == "and" else z}, {T} {z if o == "and" else d}'), 1, True, 0, 1)
        if s.simple(r):
            b = s.boolv(s.ex(r)); s.cur = sv; s.bind = sb
            if b.c is not None: return (a if b.c else cbool(False)) if o == 'and' else (cbool(True) if b.c else a)
            return V('b', s.op(f'select i1 {a.r}, i1 {b.r if o == "and" else "true"}, i1 {"false" if o == "and" else b.r}'), 1, False, 0, 1)
        A, B = s.lab(), s.lab(); f = s.blk; s.br(a.r, *((A, B) if o == 'and' else (B, A))); s.lbl(A)
        b = s.boolv(s.ex(r)); g = s.blk; q = s.tob(b); s.jmp(B); s.lbl(B); s.cur = sv; s.bind = sb
        return V('b', s.op(f'phi i1 [ {"false" if o == "and" else "true"}, %{f} ], [ {q}, %{g} ]'), 1, False, 0, 1)

    def branch(s, c, pos, x, mask=None):
        sv = dict(s.cur); sb = dict(s.bind); m = s.mask; s.facts(c, pos)
        if mask: s.mask = s.land(m, mask)
        r = s.ex(x); s.cur = sv; s.bind = sb; s.mask = m; return r

    def condx(s, x):
        c = s.boolv(s.ex(x[1]))
        if c.c is not None: return s.ex(x[2] if c.c else x[3])
        if s.W:
            q = s.tob(c, True); n = s.op(f'xor <{s.W} x i1> {q}, {s.tob(cbool(True), True)}')
            a = s.branch(x[1], True, x[2], None if s.simple(x[2]) else q); b = s.branch(x[1], False, x[3], None if s.simple(x[3]) else n)
            return s.sel(c, a, b)
        if s.simple(x[2]) and s.simple(x[3]): return s.sel(c, s.branch(x[1], True, x[2]), s.branch(x[1], False, x[3]))
        A, B, E = s.lab(), s.lab(), s.lab(); key = ('cond', id(x)); s.br(c.r, A, B)
        s.lbl(A); a = s.branch(x[1], True, x[2]); s.join(key, a); s.put(key, a); s.jmp(E)
        s.lbl(B); b = s.branch(x[1], False, x[3]); s.join(key, b); s.put(key, b); s.jmp(E)
        s.lbl(E); r = s.get(key)
        if r.k == 'i' and a.k != '0' and b.k != '0' and a.k != 'f' and b.k != 'f': r.lo, r.hi = min(a.lo, b.lo), max(a.hi, b.hi)
        return r

    # anonymous slots (accumulators, phis)
    def tmp(s, key): return '%x.' + '.'.join(str(q) for q in key) + ('.v' if s.W else '')
    def put(s, key, v, vec=False):
        ty, w = s.sty(key, vec); p = s.slot(s.tmp(key), s.vty(ty, vec))
        s.e(f'store {s.vty(ty, vec)} {s.tof(v, vec) if ty == "double" else s.cast(v, w, vec)}, ptr {p}')
    def get(s, key, vec=False):
        if key not in s.vt: return V('0')
        ty, w = s.sty(key, vec); p = s.slot(s.tmp(key), s.vty(ty, vec)); r = s.op(f'load {s.vty(ty, vec)}, ptr {p}')
        return V('f', r, 64, vec) if ty == 'double' else V('i', r, w, vec, *s.vt[key][1:])

    def fn(s, f, x):
        if f == 'len':
            v = s.ex(x)
            if v.k == 'S': return const(v.n)
            if v.k != 'A': raise Err('len needs an array')
            return s.dim(v.arr, 0)
        if f in ('sort', 'tally'): return s.arrx(('fn', f, x))
        v = s.ex(x)
        if v.k == '0': return v
        if f == 'sqrt':
            if v.c is not None: return const(float(v.c)**.5)
            if v.v: s.seen(64)
            return V('f', s.op(f'call {s.vty("double", v.v)} @llvm.sqrt.{f"v{s.W}f64" if v.v else "f64"}({s.vty("double", v.v)} {s.tof(v)})') if not s.decl.add(f'declare {s.vty("double", v.v)} @llvm.sqrt.{f"v{s.W}f64" if v.v else "f64"}({s.vty("double", v.v)})') else '', 64, v.v)
        if f == 'float': return V('f', s.tof(v), 64, v.v, c=float(v.c) if v.c is not None else None)
        if f in ('int', 'floor'):
            if v.k != 'f': return v
            r = s.intr('floor', s.tof(v), v.v) if f == 'floor' else s.tof(v); q = s.dry(lambda: s.fbound(x))
            if v.v: s.seen(64)
            return V('i', s.op(f'fptosi {s.vty("double", v.v)} {r} to {s.vty("i64", v.v)}'), 64, v.v, *q)
        if f == 'abs':
            if v.k == 'f': return V('f', s.intr('fabs', s.tof(v), v.v), 64, v.v)
            return s.minmax('max', v, s.arith('-', const(0), v)) if v.lo < 0 else v
        if f == 'ones':
            w = v.w if v.k == 'i' and v.w >= 32 else 32; T = s.vty(f'i{w}', v.v)
            return V('i', s.call(T, f'llvm.ctpop.{f"v{s.W}" if v.v else ""}i{w}', f'{T} {s.cast(v, w)}'), w, v.v, 0, 64)
        raise Err(f)

    # ------------------------------------------------------------ arrays
    def aty(s, a):
        A = s.arrs[a]
        if A.ek == 'f': return 'double', 64, False
        if A.bytes: return 'i8', 8, True
        if s.isbit(a): return 'i1', 1, True
        if A.lo >= 0:
            for w in (8, 16):
                if A.hi < (1 << w): return f'i{w}', w, True
        w = width(A.lo, A.hi); return f'i{w}', w, False
    def isbit(s, a):
        A = s.arrs[a]; return a in s.strided and A.ek == 'i' and A.lo >= 0 and A.hi <= 1 and A.dims is not None and len(A.dims) == 1 and A.dims[0] is not None and s.nset.get(a) == 1 and a not in s.shared
    def ajoin(s, a, v=None, dims=None, bytes=False):
        A = s.arrs.get(a)
        if A is None: A = s.arrs[a] = Arr(); s.changed = True
        if bytes and not A.bytes: A.bytes = True; s.changed = True
        if v is not None and v.k != '0':
            o = (A.ek, A.lo, A.hi); k = 'f' if v.k == 'f' or A.ek == 'f' else 'i'
            if k == 'f': A.ek, A.lo, A.hi = 'f', 0, 0
            elif A.ek == '0': A.ek, A.lo, A.hi = 'i', v.lo, v.hi
            elif v.lo < A.lo or v.hi > A.hi: A.lo, A.hi = s.widen(min(A.lo, v.lo), max(A.hi, v.hi))
            if (A.ek, A.lo, A.hi) != o: s.changed = True
        if dims is not None:
            if A.dims is None: A.dims = list(dims); s.changed = True
            else:
                if len(A.dims) != len(dims): raise Err('array rank changes')
                n = [p if p == q else None for p, q in zip(A.dims, dims)]
                if n != A.dims: A.dims = n; s.changed = True
        return A
    def static(s, a):
        A = s.arrs[a]; return A.dims is not None and None not in A.dims and not A.bytes
    def nelem(s, a):
        n = 1
        for d in s.arrs[a].dims: n *= d
        return n
    def dim(s, a, d):
        A = s.arrs.get(a)
        if A is None or A.dims is None: return V('0')
        if d >= len(A.dims): raise Err('too many indices')
        if A.dims[d] is not None: return const(A.dims[d])
        return V('i', s.op(f'load i64, ptr {s.aslot(a, f"n{d}")}'), 64, lo=0, hi=(1 << 40))
    def aslot(s, a, what, ty='i64'):
        if a in s.shared:
            n = f'@{what}.{a}'
            if n not in s.gname: s.gname[n] = 1; s.glob.append(f'{n} = internal global {ty} {"null" if ty == "ptr" else 0}')
            return n
        return s.slot(f'%{what}.{a}', ty)
    def ptr(s, a, alt=False):
        ty, w, _ = s.aty(a)
        if s.static(a):
            n = s.nelem(a); nb = (n+63)//64*8 if ty == 'i1' else n*w//8
            T = f'[{(n+63)//64} x i64]' if ty == 'i1' else f'[{n} x {ty}]'
            if nb <= 4096 and a not in s.shared and a not in s.mut and s.fmain: return s.slot(f'%m.{a}', T)
            for q in ('', '.b') if a in s.mut else ('',):
                g = f'@m.{a}{q}'
                if g not in s.gname:
                    s.gname[g] = 1; pad = 128*8//w if ty != 'i1' else 0
                    s.glob.append(f'{g} = internal global [{n+pad if ty != "i1" else (n+63)//64} x {ty if ty != "i1" else "i64"}] zeroinitializer, align 64')
                    if nb >= 1 << 22 and s.fmain: s.big.append((g, nb))
            if a not in s.mut: return f'@m.{a}'
        p = s.aslot(a, 'q' if alt else 'p', 'ptr'); return s.op(f'load ptr, ptr {p}')

    def index(s, x):
        if x[1][0] != 'var':
            v = s.ex(x[1]); a = v.arr
            if v.k == '0': return v
        else: a = x[1][1]
        if s.recur and a == s.recur[0]: return s.recur[1](x[2])
        if a in getattr(s, 'wvf', ()) and a in s.wv: return V('f', s.op(f'load double, ptr {s.wv[a]}'), 64)
        if a in getattr(s, 'wv', {}): return V('i', s.op(f'load i64, ptr {s.wv[a]}'), 64, lo=I64[0], hi=I64[1])
        if a not in s.arrs or s.arrs[a].dims is None or s.arrs[a].ek == '0' and not s.arrs[a].bytes:
            if a not in s.arrs and a in s.vt: raise Err('indexing a number')
            for q in x[2]: s.ex(q)
            return V('0')
        A = s.arrs[a]
        if len(x[2]) != len(A.dims): raise Err(f'{a.split(".")[0]} has {len(A.dims)} dimension(s)')
        ix = [s.ixval(a, d, q) for d, q in enumerate(x[2])]
        if a in s.lazy and A.ek == 'i': return V('i', s.call('i64', 'rt_select', f'ptr {s.ptr(a)}', f'i64 {s.cast(s.dim(a, 0), 64)}', f'i64 {s.cast(ix[0], 64)}'), 64, lo=I64[0], hi=I64[1])
        return s.aload(a, ix)
    def ixval(s, a, d, q):
        if q[0] == 'num' and q[1] < 0: return s.arith('+', s.dim(a, d), q and const(q[1]), 64)
        v = s.ex(q, 64)
        if v.k == 'f': raise Err('array index must be an integer')
        if v.k == '0': v = const(0)
        if s.o.check and not s.W:
            i = s.cast(v, 64); n = s.cast(s.dim(a, d), 64); ok, bad = s.lab(), s.lab()
            s.br(s.op(f'icmp ult i64 {i}, {n}'), ok, bad); s.lbl(bad); s.call('void', 'rt_oob'); s.e('unreachable'); s.lbl(ok)
        return v
    def linear(s, a, ix):
        r = ix[0]
        for d in range(1, len(ix)): r = s.arith('+', s.arith('*', r, s.dim(a, d), 64), ix[d], 64)
        return r
    def range_of(s, a):
        A = s.arrs[a]; return (0, 255) if A.bytes else (A.lo, A.hi)
    def aload(s, a, ix):
        ty, w, uns = s.aty(a); i = s.linear(a, ix); lo, hi = s.range_of(a); p = s.ptr(a)
        def wrap(r, vec):
            if ty == 'double': return V('f', r, 64, vec)
            if uns:
                nw = max(width(lo, hi), s.lw if vec else 8)
                if nw > w: r = s.op(f'zext {s.vty(ty, vec)} {r} to {s.vty(f"i{nw}", vec)}'); return V('i', r, nw, vec, lo, hi)
            return V('i', r, w, vec, lo, hi)
        if ty == 'i1':
            I = s.cast(i, 64, i.v); vec = i.v
            if vec: raise Err('internal: bitset in lanes')
            b = s.op(f'load i8, ptr {s.op(f"getelementptr i8, ptr {p}, i64 {s.op(f"lshr i64 {I}, 3")}")}')
            sh = s.op(f'and i8 {s.op(f"trunc i64 {I} to i8")}, 7'); return V('b', s.op(f'trunc i8 {s.op(f"lshr i8 {b}, {sh}")} to i1'), 1, False, 0, 1)
        al = f'align {w//8}'
        if not i.v: return wrap(s.op(f'load {ty}, ptr {s.op(f"getelementptr {ty}, ptr {p}, i64 {s.cast(i, 64)}")}, {al}{s.acc()}'), False)
        T = s.vty(ty, True); s.seen(width(lo, hi) if ty != 'double' else 64)
        if i.st in (1, -1):
            b = i.base if i.st == 1 else s.arith('-', i.base, const(s.W-1), 64)
            q = s.op(f'getelementptr {ty}, ptr {p}, i64 {s.cast(b, 64)}')
            rev = '<' + ', '.join(f'i32 {s.W-1-j}' for j in range(s.W)) + '>'
            if s.mask and not s.padded:
                m = s.mask if i.st == 1 else s.op(f'shufflevector <{s.W} x i1> {s.mask}, <{s.W} x i1> poison, <{s.W} x i32> {rev}')
                r = s.call(T, f'llvm.masked.load.v{s.W}{"f64" if ty == "double" else ty}.p0', f'ptr {q}', f'i32 {w//8}', f'<{s.W} x i1> {m}', f'{T} zeroinitializer')
            else: r = s.op(f'load {T}, ptr {q}, {al}')
            if i.st == -1: r = s.op(f'shufflevector {T} {r}, {T} poison, <{s.W} x i32> {rev}')
            return wrap(r, True)
        s.seen(64)
        q = s.op(f'getelementptr {ty}, ptr {p}, <{s.W} x i64> {s.cast(i, 64, True)}')
        r = s.call(T, f'llvm.masked.gather.v{s.W}{"f64" if ty == "double" else ty}.v{s.W}p0', f'<{s.W} x ptr> {q}', f'i32 {w//8}', f'<{s.W} x i1> {s.mask or s.tob(cbool(True), True)}', f'{T} zeroinitializer')
        return wrap(r, True)
    def astore(s, a, i, v, p=None):
        """store v at linear index i"""
        ty, w, _ = s.aty(a); p = p or s.ptr(a)
        if ty == 'i1':
            I = s.cast(i, 64); q = s.op(f'getelementptr i8, ptr {p}, i64 {s.op(f"lshr i64 {I}, 3")}'); sh = s.op(f'and i8 {s.op(f"trunc i64 {I} to i8")}, 7')
            m = s.op(f'shl i8 1, {sh}'); o = s.op(f'load i8, ptr {q}'); c = s.boolv(v)
            clr = s.op(f'and i8 {o}, {s.op(f"xor i8 {m}, -1")}'); st = s.op(f'or i8 {o}, {m}')
            s.e(f'store i8 {(st if c.c else clr) if c.c is not None else s.op(f"select i1 {c.r}, i8 {st}, i8 {clr}")}, ptr {q}'); return
        vec = i.v; r = s.tof(v, vec) if ty == 'double' else s.cast(v, w, vec); T = s.vty(ty, vec); al = f'align {w//8}'
        if not vec: s.e(f'store {ty} {r}, ptr {s.op(f"getelementptr {ty}, ptr {p}, i64 {s.cast(i, 64)}")}, {al}{s.acc()}'); return
        if i.st == 1:
            q = s.op(f'getelementptr {ty}, ptr {p}, i64 {s.cast(i.base, 64)}')
            if s.mask and not s.padded: s.call('void', f'llvm.masked.store.v{s.W}{"f64" if ty == "double" else ty}.p0', f'{T} {r}', f'ptr {q}', f'i32 {w//8}', f'<{s.W} x i1> {s.mask}')
            else: s.e(f'store {T} {r}, ptr {q}, {al}')
            return
        q = s.op(f'getelementptr {ty}, ptr {p}, <{s.W} x i64> {s.cast(i, 64, True)}')
        s.call('void', f'llvm.masked.scatter.v{s.W}{"f64" if ty == "double" else ty}.v{s.W}p0', f'{T} {r}', f'<{s.W} x ptr> {q}', f'i32 {w//8}', f'<{s.W} x i1> {s.mask or s.tob(cbool(True), True)}')

    def arrx(s, x):
        """array expression in value position: materialise into an anonymous array"""
        k = x[0]
        if k == 'stream' and x[1] == 'arg': return V('i', s.call('i64', 'rt_arg'), 64, lo=I64[0], hi=I64[1])
        if k == 'fn' and x[1] == 'tally':
            if x[2] not in (('stream', 'words'), ('stream', 'lines')): raise Err('tally works on words or lines')
            return V('T', s.call('i64', 'rt_tally', f'i32 {int(x[2][1] == "lines")}'), n=None)
        if k == 'slice':
            v = s.ex(x[1])
            if v.k == 'T': 
                if x[2]: raise Err('tables support [:n]')
                return V('T', s.cast(s.minmax('min', V('i', v.r, 64, lo=0, hi=I64[1]), s.ex(x[3])), 64))
        n = f'tmp{id(x)}'; s.nset.setdefault(n, 1); s.aset(n, x); return V('A', arr=n)

    def alloc_dims(s, a, dims, alt=False):
        """make room for an array with the given extent values; returns data pointer"""
        A = s.arrs[a]; ty, w, _ = s.aty(a)
        if s.static(a):
            if a in s.mut:
                P, Q = s.aslot(a, 'p', 'ptr'), s.aslot(a, 'q', 'ptr'); s.ptr_init(a, P, Q)
                return s.op(f'load ptr, ptr {Q if alt else P}')
            p = s.ptr(a)
            for g, nb in s.big:
                if g == p: s.call('void', 'rt_huge', f'ptr {g}', f'i64 {nb}')
            s.big = []
            return p
        n = const(1)
        for d in dims: n = s.arith('*', n, d, 64)
        nb = s.op(f'mul i64 {s.cast(n, 64)}, {w//8}')
        P = s.aslot(a, 'q' if alt else 'p', 'ptr'); C = s.aslot(a, 'cq' if alt else 'cp')
        s.zero_init(P, 'ptr null'); s.zero_init(C, 'i64 0')
        g, k = s.lab(), s.lab(); s.br(s.op(f'icmp ugt i64 {nb}, {s.op(f"load i64, ptr {C}")}'), g, k); s.lbl(g)
        s.e(f'store ptr {s.call("ptr", "rt_alloc", f"i64 {nb}")}, ptr {P}'); s.e(f'store i64 {nb}, ptr {C}'); s.jmp(k); s.lbl(k)
        return s.op(f'load ptr, ptr {P}')
    def zero_init(s, p, v):
        if p[0] == '%' and ('z', p) not in s.alloc_z(): s.alloc_z().add(('z', p)); s.out.insert(0, f'  store {v}, ptr {p}')
    def alloc_z(s):
        if getattr(s, '_zf', None) is not s.alloc: s._zf = s.alloc; s._z = set()
        return s._z
    def ptr_init(s, a, P, Q):
        s.ptr(a)
        if ('z', P) not in s.alloc_z():
            s.alloc_z().add(('z', P)); s.out.insert(0, f'  store ptr @m.{a}, ptr {P}'); s.out.insert(0, f'  store ptr @m.{a}.b, ptr {Q}')
    def setdims(s, a, dims):
        for d, v in enumerate(dims):
            if s.arrs[a].dims[d] is None: s.e(f'store i64 {s.cast(v, 64)}, ptr {s.aslot(a, f"n{d}")}')

    def aset(s, a, x):
        """a = array expression"""
        k = x[0]
        if k == 'block':
            s.stmts(x[1][:-1], x[1][-1]); return s.aset(a, x[1][-1][1][0])
        if k == 'comp':
            rec = [n for n in walk(x) if n[0] == 'idx' and n[1] == ('var', a)] if s.nset.get(a) == 1 and a not in s.mut or a not in s.arrs or getattr(s.arrs[a], 'selfref', 0) else []
            if rec and not (a in s.mut and s.arrs.get(a) and s.arrs[a].dims and not getattr(s.arrs[a], 'selfref', 0)):
                s.arrs.setdefault(a, Arr()).selfref = 1; return s.recurrence(a, x)
            return s.comp(a, x)
        if k == 'lit':
            rows = x[1]; two = rows and rows[0][0] == 'lit'; vals = [c for r in rows for c in r[1]] if two else rows
            dims = [len(rows), len(rows[0][1])] if two else [len(rows)]; vs = [s.ex(c) for c in vals]
            for v in vs: s.ajoin(a, v)
            s.ajoin(a, dims=dims); ty, w, _ = s.aty(a)
            if all(v.c is not None for v in vs) and (len(vs) > 64 or a in s.shared) and a not in s.mut and s.static(a) and s.nset.get(a) == 1 and ty != 'i1':
                if f'@m.{a}' not in s.gname:
                    s.gname[f'@m.{a}'] = 1; s.glob.append(f'@m.{a} = internal global [{len(vs)} x {ty}] [' + ', '.join(f'{ty} {s.tof(v) if ty == "double" else int(v.c)}' for v in vs) + '], align 64')
                return
            p = s.alloc_dims(a, [const(d) for d in dims]); s.setdims(a, [const(d) for d in dims])
            for i, v in enumerate(vs): s.astore(a, const(i), v, p)
            return
        if k == 'var':                                                  # copy
            b = x[1]
            if b == a: return
            B = s.arrs[b]
            if B.dims is None: s.ajoin(a); return
            us = [f'u{i}.{a}' for i in range(len(B.dims))]
            return s.comp(a, ('comp', [('rng', u, ('num', 0), ('dim', ('var', b), i), ('num', 1), False) for i, u in enumerate(us)], ('idx', ('var', b), [('var', u) for u in us])))
        if k == 'stream':
            if x[1] == 'ints':
                s.ajoin(a, V('i', lo=I64[0], hi=I64[1]), [None]); n = s.call('i64', 'rt_ints', f'ptr {s.aslot(a, "p", "ptr")}')
            else:
                if x[1] in ('words', 'lines'): raise Err(f'{x[1]} can be iterated, destructured or tallied, not stored')
                s.ajoin(a, dims=[None], bytes=True); n = s.call('i64', 'rt_bytes', f'ptr {s.aslot(a, "p", "ptr")}')
            s.e(f'store i64 {n}, ptr {s.aslot(a, "n0")}'); return
        if k == 'slice':
            v = s.ex(x[1]); b = v.arr; B = s.arrs[b]
            if B.dims is None: return
            s.ajoin(a, None if B.bytes or B.ek == '0' else V('f') if B.ek == 'f' else V('i', lo=B.lo, hi=B.hi), [None], bytes=B.bytes)
            lo = s.ex(x[2]) if x[2] else const(0); hi = s.ex(x[3]) if x[3] else s.dim(b, 0)
            if hi.k == 'i' and hi.hi < 0: hi = s.arith('+', s.dim(b, 0), hi, 64)
            if lo.k == 'i' and lo.hi < 0: lo = s.arith('+', s.dim(b, 0), lo, 64)
            u = f'u.{a}'; n = s.minmax('max', s.arith('-', hi, lo, 64), const(0))
            tk = ('sl', id(x)); s.join(tk, n); s.put(tk, n); s.bind['n.'+u] = s.get(tk)
            tk = ('so', id(x)); s.join(tk, lo); s.put(tk, lo); s.bind['o.'+u] = s.get(tk)
            return s.comp(a, ('comp', [('rng', u, ('num', 0), ('var', 'n.'+u), ('num', 1), False)], ('idx', ('var', b), [('bin', '+', ('var', u), ('var', 'o.'+u))])))
        if k == 'fn' and x[1] == 'sort':
            s.ajoin(a, V('i', lo=I64[0], hi=I64[1]) if s.kind(x[2]) != 'f' else V('f'))
            s.aset(a, x[2])
            if s.arrs[a].dims is None or a in s.lazy and s.arrs[a].ek == 'i': return
            if len(s.arrs[a].dims) != 1: raise Err('sort needs a 1-D array')
            s.call('void', 'rt_sortf' if s.arrs[a].ek == 'f' else 'rt_sort', f'ptr {s.ptr(a)}', f'i64 {s.cast(s.dim(a, 0), 64)}'); return
        raise Err(f'not an array expression: {k}')
    def kind(s, x):
        if x[0] == 'stream': return 'i'
        if x[0] == 'var' and x[1] in s.arrs: return s.arrs[x[1]].ek
        if x[0] == 'comp':
            return s.dry(lambda: s.probe(x))
        return 'i'
    def probe(s, x):
        r = [None]; s.loops(x[1], lambda: r.__setitem__(0, s.ex(x[2]).k), None); return r[0]

    # ------------------------------------------------------------ loops
    def extent(s, g):
        """(lo, hi_exclusive, step) values of a range generator"""
        lo = s.ex(('bound', g[2], True)); hi = s.ex(('bound', g[3], g[5]), 64); st = s.ex(g[4])
        if g[5]: hi = s.arith('+', hi, const(1), 64)
        return lo, hi, st
    def trip(s, g):
        lo, hi, st = s.extent(g)
        if lo.c == 0 and st.c == 1: return s.minmax('max', hi, const(0)) if hi.lo < 0 else hi
        n = s.arith('-', hi, lo, 64)
        if st.c != 1: n = s.arith('//', s.arith('+', n, s.arith('-', st, const(1), 64), 64), st, 64)
        return s.minmax('max', n, const(0))
    def for_i(s, lo, hi, st, body, md=''):
        """scalar counted loop; body(index value). lo, hi, st are i64-able scalar values"""
        if lo.k == '0' or hi.k == '0' : lo, hi = (const(0), const(1)) if hi.k == '0' else (lo, hi); 
        if lo.k == '0': lo = const(0)
        if lo.c is not None and hi.c is not None and lo.c >= hi.c: return
        L, H, S = s.cast(lo, 64), s.cast(hi, 64), s.cast(st, 64); s.t += 1; p = s.slot(f'%i{s.t}', 'i64'); hd, bd, en = s.lab(), s.lab(), s.lab()
        s.e(f'store i64 {L}, ptr {p}')
        if lo.c is not None and hi.lo > lo.c: s.jmp(bd)
        else: s.br(s.op(f'icmp slt i64 {L}, {H}'), bd, en)
        s.lbl(bd); i = s.op(f'load i64, ptr {p}')
        body(V('i', i, 64, lo=lo.lo, hi=max(lo.lo, hi.hi-1)))
        if s.W and not md: md = s.nounroll()
        n = s.op(f'add {"nuw " if lo.lo >= 0 else ""}nsw i64 {i}, {S}'); s.e(f'store i64 {n}, ptr {p}')
        s.br(s.op(f'icmp slt i64 {n}, {H}'), bd, en, md); s.lbl(en)

    def nounroll(s):
        a = len(s.md); s.md += [f'!{a} = distinct !{{!{a}, !{a+1}}}', f'!{a+1} = !{{!"llvm.loop.unroll.disable"}}']; return f', !llvm.loop !{a}'
    def loops(s, gens, body, on_index, md='', depth=0):
        """scalar loop nest. on_index: list receiving zero-based index values"""
        if not gens: return body()
        g, rest = gens[0], gens[1:]; last = not any(x[0] != 'if' for x in rest)
        if g[0] == 'if':
            c = s.boolv(s.ex(g[1])); sv = dict(s.cur); sb = dict(s.bind); s.facts(g[1])
            if s.W:
                m = s.mask; s.mask = s.land(m, s.tob(c, True)) if c.c is None or not c.c else m
                s.loops(rest, body, on_index, md); s.mask = m; s.cur = sv; s.bind = sb; return
            if c.c is not None:
                if c.c: s.loops(rest, body, on_index, md)
                else: s.dry(lambda: s.loops(rest, body, on_index, md))
                s.cur = sv; s.bind = sb; return
            a, b = s.lab(), s.lab(); s.br(c.r, a, b); s.lbl(a); s.loops(rest, body, on_index, md); s.jmp(b); s.lbl(b); s.cur = sv; s.bind = sb; return
        if g[0] == 'each': return s.each(g, lambda: s.loops(rest, body, on_index, md), md if last else '')
        lo, hi, st = s.extent(g)
        if lo.k == '0' or hi.k == '0': lo = lo if lo.k != '0' else const(0); hi = hi if hi.k != '0' else const(1)
        if lo.v or hi.v:                                              # bounds differ per lane: iterate the hull under a mask
            if st.c != 1: raise Err('lane-varying range needs step 1')
            def red(v, k):
                if not v.v: return s.cast(v, 64)
                return s.call('i64', f'llvm.vector.reduce.s{k}.v{s.W}i64', f'<{s.W} x i64> {s.cast(v, 64)}')
            L = V('i', red(lo, 'min'), 64, lo=lo.lo, hi=lo.hi); H = V('i', red(hi, 'max'), 64, lo=hi.lo, hi=hi.hi)
            def b2(i):
                m = s.mask; c = s.cmp('<', i, hi)
                if lo.v: c = V('b', s.op(f'and <{s.W} x i1> {s.tob(c, True)}, {s.tob(s.cmp(">=", i, lo), True)}'), 1, True, 0, 1)
                s.mask = s.land(m, s.tob(c, True)); s.bind[g[1]] = i; s.loops(rest, body, on_index, md); s.mask = m
            return s.for_i(L, H, st, b2)
        def b(i):
            s.bind[g[1]] = i
            if on_index is not None:
                z = i if lo.c == 0 else s.arith('-', i, lo, 64)
                on_index.append(z if st.c == 1 else s.arith('//', z, st, 64))
            s.loops(rest, body, on_index, md)
            if on_index is not None: on_index.pop()
        sv = dict(s.bind); s.for_i(lo, hi, st, b, md if last else ''); s.bind = sv

    def heavy(s, it, body):
        """would unrolling duplicate real loops?"""
        sv = dict(s.bind); s.bind.update(it[-1] if it else {}); r = s.dyn(body) or any(n[0] == 'comp' and s.constnest(n[1]) is None or n[0] in ('for', 'slice', 'stream') and (n[0] != 'for' or s.constnest(n[1]) is None) for n in walk(body)); s.bind = sv; return r
    def rename(s, x, m):
        if not m: return x
        if isinstance(x, tuple):
            if x and x[0] == 'var': return ('var', m.get(x[1], x[1]))
            if x and x[0] == 'set': return ('set', [m.get(n, n) for n in x[1]], s.rename(x[2], m))
            return tuple(s.rename(y, m) for y in x)
        return [s.rename(y, m) for y in x] if isinstance(x, list) else x
    def packed(s, it, body, asg, ren):
        """unrolled loop: run the independent prefix of all iterations first and feed square roots and
        divisions of different iterations to the divider together.  Returns the statements left to do"""
        def costly(e): return any(n[0] == 'fn' and n[1] == 'sqrt' or n[0] == 'bin' and n[1] == '/' for n in walk(e))
        pre = []; done = set(); lv = {v for ix in it for v in ix}
        for q in body:
            if q[0] != 'set' or len(q[1]) != 1: break
            rd = {n[1] for n in walk(q[2]) if n[0] == 'var'}
            if rd & (asg - done) or any(n[0] in ('call', 'stream') for n in walk(q[2])): break
            if s.nset.get(q[1][0], 0) != sum(q[1][0] in r[1] for r in body if r[0] == 'set'): break       # also set elsewhere
            pre.append(q); done.add(q[1][0])
        rest = body[len(pre):]
        if len(it) < 4 or not any(costly(q[2]) for q in pre) or done & set(assigned(rest)): return body
        for q in pre:
            n, e = q[1][0], q[2][0]; vs = sorted({x[1] for x in walk(e) if x[0] == 'var'})
            pack = costly(e) and not s.isarr(e) and not any(x[0] in ('idx', 'red', 'block', 'comp') for x in walk(e))
            new = [f'{n}$z{id(q) % 9973}.{t}' for t in range(len(it))]
            for a in new: s.nset[a] = 1
            if not pack:
                for t, ix in enumerate(it): s.bind.update(ix); s.stmt(('set', [new[t]], [s.rename(e, ren[t])]))
            else:
                t = 0
                while t < len(it):
                    W = 2                       # short vectors: the chain is latency bound, wide divides are slower
                    while W > len(it)-t: W //= 2
                    vals = {v: [s.dryless(it, ren, t+j, v) for j in range(W)] for v in vs}
                    if W < 2: s.bind.update(it[t]); s.stmt(('set', [new[t]], [s.rename(e, ren[t])])); t += 1; continue
                    sb = dict(s.bind); s.W, s.lw, s.maxw, s.vecset, s.mask, s.padded = W, 64, 64, set(), None, False
                    for v in vs:
                        f = any(z.k == 'f' for z in vals[v]); T = 'double' if f else 'i64'; r = 'poison'
                        s.W = 0; el = [s.tof(z) if f else s.cast(z, 64) for z in vals[v]]; s.W = W
                        for j, z in enumerate(el): r = s.op(f'insertelement <{W} x {T}> {r}, {T} {z}, i64 {j}')
                        s.bind[v] = V('f', r, 64, True) if f else V('i', r, 64, True, min(z.lo for z in vals[v]), max(z.hi for z in vals[v]))
                    r = s.ex(e); f = r.k == 'f'; R = s.tof(r, True) if f else s.cast(r, 64, True); s.W = 0; s.vecset = set(); s.bind = sb
                    for j in range(W):
                        x = s.op(f'extractelement <{W} x {"double" if f else "i64"}> {R}, i64 {j}'); s.store(new[t+j], V('f', x, 64) if f else V('i', x, 64, lo=r.lo, hi=r.hi))
                    t += W
            for t in range(len(it)): ren[t][n] = new[t]
        return rest
    def dryless(s, it, ren, t, v): return it[t][v] if v in it[t] else s.load(ren[t].get(v, v))
    def constnest(s, gens, limit=32):
        """all index tuples of a loop nest whose bounds are compile time constants, or None"""
        out = []; sv = dict(s.bind)
        def go(gs, cur):
            if not gs: out.append(dict(cur)); return len(out) <= limit
            g = gs[0]
            if g[0] != 'rng': return False
            lo, hi, st = s.dry(lambda: s.extent(g))
            if None in (lo.c, hi.c, st.c) or lo.k == '0' or hi.k == '0' or hi.c-lo.c > limit*st.c: return False
            for i in range(int(lo.c), int(hi.c), int(st.c)):
                s.bind[g[1]] = cur[g[1]] = const(i)
                if not go(gs[1:], cur): return False
            return True
        ok = go(gens, {}); s.bind = sv; return out if ok else None
    def each(s, g, body, md=''):
        x = g[2]; u = g[1]; sv = dict(s.bind)
        if x == ('stream', 'ints') and s.nints == 1:
            h, b, e = s.lab(), s.lab(), s.lab(); p = s.slot(f'%{u}.in', 'i64'); s.jmp(h); s.lbl(h)
            s.br(s.call('i1', 'rt_int', f'ptr {p}'), b, e); s.lbl(b)
            s.bind[u] = V('i', s.op(f'load i64, ptr {p}'), 64, lo=I64[0], hi=I64[1]); body(); s.jmp(h); s.lbl(e); s.bind = sv; return
        if x == ('stream', 'bytes'):
            h, b, e = s.lab(), s.lab(), s.lab(); p = s.slot(f'%{u}.in', 'ptr'); s.jmp(h); s.lbl(h)
            n = s.call('i64', 'rt_chunk', f'ptr {p}'); s.br(s.op(f'icmp sgt i64 {n}, 0'), b, e); s.lbl(b); q = s.op(f'load ptr, ptr {p}')
            def bb(i):
                r = s.op(f'load i8, ptr {s.op(f"getelementptr i8, ptr {q}, i64 {i.r}")}'); s.bind[u] = V('i', s.op(f'zext i8 {r} to i16'), 16, lo=0, hi=255); body()
            s.for_i(const(0), V('i', n, 64, lo=1, hi=65536), const(1), bb); s.jmp(h); s.lbl(e); s.bind = sv; return
        if x[0] == 'stream' and x[1] in ('words', 'lines'):
            s.ajoin(u, dims=[None], bytes=True); h, b, e = s.lab(), s.lab(), s.lab(); s.jmp(h); s.lbl(h)
            s.br(s.call('i1', 'rt_token', f'i32 {int(x[1] == "lines")}', f'ptr {s.aslot(u, "p", "ptr")}', f'ptr {s.aslot(u, "n0")}'), b, e); s.lbl(b); body(); s.jmp(h); s.lbl(e); return
        v = s.ex(x); a = v.arr
        if v.k == '0' or s.arrs[a].dims is None: s.bind[u] = V('0'); body(); s.bind = sv; return
        if v.k != 'A': raise Err('can only iterate arrays and input streams')
        n = const(1)
        for d in range(len(s.arrs[a].dims)): n = s.arith('*', n, s.dim(a, d), 64)
        def b(i):
            s.bind[u] = s.aload1(a, i); body()
        s.for_i(const(0), n, const(1), b, md); s.bind = sv
    def aload1(s, a, i):
        A = s.arrs[a]; d = A.dims; A.dims = [None] if len(d) > 1 else d
        ty = s.aty(a)[0]
        try:
            if len(d) == 1: return s.aload(a, [i])
        finally: A.dims = d
        ty, w, uns = s.aty(a); p = s.ptr(a); r = s.op(f'load {ty}, ptr {s.op(f"getelementptr {ty}, ptr {p}, i64 {s.cast(i, 64)}")}, align {w//8}{s.acc()}')
        if ty == 'double': return V('f', r, 64)
        lo, hi = s.range_of(a)
        if uns and width(lo, hi) > w: r = s.op(f'zext {ty} {r} to i{width(lo, hi)}'); w = width(lo, hi)
        return V('i', r, w, lo=lo, hi=hi)

    # ------------------------------------------------------------ lane engine (SPMD)
    def dyn(s, x):
        """does x contain a loop whose trip count is not a small constant?"""
        for n in walk(x):
            if n[0] == 'while': return True
            if n[0] == 'red' and not s.small(n): return True
        return False
    def flat(s, gens, body):
        """with constant outer indices the body has no real loops left"""
        it = s.constnest(gens)
        if not it: return False
        sv = dict(s.bind); s.bind.update(it[-1]); r = not s.dyn(body); s.bind = sv; return r
    def small(s, x):
        n = 1
        for g in x[2]:
            if g[0] == 'if': continue
            if g[0] != 'rng': return False
            t = s.dry(lambda: s.trip(g))
            if t.c is None: return False
            n *= max(t.c, 1)
        return n <= 16
    def lanable(s, x):
        for n in walk(x):
            if n[0] in ('call', 'comp', 'lit', 'stream', 'setix', 'slice', 'str') or n[0] == 'fn' and n[1] in ('sort', 'tally'): return False
            if n[0] == 'var' and n[1] in s.arrs and s.isbit(n[1]): return False
            if n[0] == 'for': return False
            if n[0] == 'each' and n[2][0] != 'var': return False
        return True
    def use_lanes(s, gens, body):
        if s.W or s.o.vb < 16 or s.o.check: return False
        ls = [i for i, g in enumerate(gens) if g[0] != 'if']
        if not ls or gens[ls[-1]][0] != 'rng' or gens[ls[-1]][4] != ('num', 1): return False
        q = [body, gens[ls[-1]+1:]]
        return s.dyn(q) and s.lanable(q) and s.pays(q)
    def pays(s, x):
        """cost model: divergent loops and integer work only profit from lanes if the target has the instructions"""
        ns = list(walk(x)); loop = any(n[0] == 'while' for n in ns)
        div = any(n[0] == 'bin' and n[1] in ('%', '//') and n[3][0] != 'num' for n in ns)
        flt = any(n[0] == 'num' and isinstance(n[1], float) or n[0] == 'bin' and n[1] == '/' or n[0] == 'fn' and n[1] in ('sqrt', 'float') or n[0] == 'idx' and n[1][0] == 'var' and n[1][1] in s.arrs and s.arrs[n[1][1]].ek == 'f' for n in ns)
        if s.o.vb == 16: return flt and not (loop and div)
        return True

    def lanes(s, key, gens, body, sink, comp=False, over=None):
        """run body for W values of the innermost generator at once. sink(value, lane_index, mask)"""
        li = [i for i, g in enumerate(gens) if g[0] != 'if'][-1]; outer, g, conds = gens[:li], gens[li], gens[li+1:]
        info = s.lane.get(key, (8 if over else 32, 1)); K = 1 if over else max(1, min(8, 26 // (info[1]+2))); K = 1 << (K.bit_length()-1)
        W = s.o.vb*8//info[0]*K
        tc = s.dry(lambda: s.trip(g)) if not over else s.arith('-', over[1], over[0])
        while W > 64 and not over: W //= 2
        while tc.c is not None and W > max(tc.c, 1): W //= 2
        ref = None if conds else s.shape(body)
        def inner():
            lo, hi, _ = s.extent(g)
            if hi.k == '0': hi = const(1)
            z0 = lo.c == 0 or not comp
            if over: lo, hi = over
            s.W, s.lw, s.maxw, s.vecset, s.mask, s.whilemask, s.padded = W, info[0] if s.o.vb == 64 else min(info[0], 32), 8 if over else 32, set(), None, False, False
            sv = dict(s.bind); one = const(1)
            if ref and s.o.vb >= 32: s.recycle(g, lo, hi, ref, sink, comp)
            else:
                wide = comp and lo.c is not None and hi.c is not None and hi.c-lo.c >= W
                def b(i):
                    if wide: i = s.minmax('min', i, const(hi.c-W)); 
                    x = V('i', None, 0, True, lo.lo, max(lo.lo, hi.hi-1), st=1, base=i); s.bind[g[1]] = x
                    if not (wide or lo.c is not None and hi.c is not None and (hi.c-lo.c) % W == 0): s.mask = s.tob(s.cmp('<', V('i', s.cast(x, 64), 64, True, lo.lo, I64[1]), hi), True)
                    def f(): v = s.ex(body); sink(v, x if z0 else s.arith('-', x, lo), s.mask)
                    s.loops(conds, f, None); s.mask = None
                if W >= 2: s.for_i(lo, hi, const(W), b)
            n = (s.maxw, len(s.vecset)); s.W = 0; s.mask = None; s.vecset = set(); s.bind = sv; s.whilemask = False; s.nofrz = set()
            o = s.lane.get(key, (8 if over else 32, 1)); s.note(key, (max(o[0], n[0]), max(o[1], n[1])))
        if over: inner()
        else: s.loops(outer, inner, s.cursor if comp else None)
        return W

    def shape(s, body):
        """body = pre-statements, exactly one while loop, post-expression  ->  recyclable lanes"""
        if body[0] != 'block': return None
        b = body[1]; w = [i for i, st in enumerate(b) if st[0] == 'while']
        if len(w) != 1 or any(s.dyn(st) for i, st in enumerate(b) if i != w[0]) or s.dyn(b[w[0]][2]) or s.dyn(b[w[0]][1]): return None
        return b[:w[0]], b[w[0]], b[w[0]+1:]

    def recycle(s, g, lo, hi, ref, sink, comp):
        """every lane that finishes its item immediately receives the next item"""
        pre, wh, post = ref; W = s.W; T = f'<{W} x i1>'; u = g[1]; iw = 32 if s.lw <= 32 and hi.hi+2*W < 1 << 31 and lo.lo > -(1 << 31) else 64
        xp = s.slot(f'%lv.{u}', f'<{W} x i{iw}>'); act = s.slot(f'%act.{u}', T); val = s.slot(f'%val.{u}', T); nx = s.slot(f'%nx.{u}', 'i64')
        L, H = s.cast(lo, 64), s.cast(hi, 64); Hx = s.cast(hi, iw); full = s.tob(cbool(True), True); rng = (lo.lo, max(lo.lo, hi.hi-1))
        def bindx(): s.bind[u] = V('i', s.op(f'load <{W} x i{iw}>, ptr {xp}'), iw, True, *rng); s.seen(width(*rng))
        names = {n[1] for n in walk(post) if n[0] == 'var'}
        def start(mask):
            bindx(); s.mask = mask; s.whilemask = False
            for st in pre: s.stmt(st)
            s.mask = None
        asg = set(assigned(pre)) | set(assigned([wh])); base = {k: v for k, v in s.cur.items() if k not in asg}
        s.e(f'store <{W} x i{iw}> {s.op(f"add <{W} x i{iw}> {s.splat(f"i{iw}", s.cast(lo, iw))}, {s.iota(iw)}")}, ptr {xp}')
        v0 = s.op(f'icmp slt <{W} x i{iw}> {s.op(f"load <{W} x i{iw}>, ptr {xp}")}, {s.splat(f"i{iw}", Hx)}')
        s.e(f'store {T} {v0}, ptr {val}'); s.e(f'store i64 {s.op(f"add i64 {L}, {W}")}, ptr {nx}')
        s.vecset = set(); start(v0); s.e(f'store {T} {v0}, ptr {act}')
        head, step, ret, fill, done = (s.lab() for _ in range(5)); s.jmp(head); s.lbl(head); s.cur = dict(base)
        a0 = s.op(f'load {T}, ptr {act}'); bindx(); s.mask = a0; a = s.land(a0, s.tob(s.boolv(s.ex(wh[1])), True)); s.mask = None; bits = s.op(f'bitcast {T} {a} to i{W}')
        cnt = s.call(f'i{W}', f'llvm.ctpop.i{W}', f'i{W} {bits}'); left = s.op(f'icmp slt i64 {s.op(f"load i64, ptr {nx}")}, {H}')
        thr = s.op(f'select i1 {left}, i{W} {W - max(1, W//4)}, i{W} 0')
        s.br(s.op(f'icmp ugt i{W} {cnt}, {thr}'), step, ret)
        # one step of the loop for all active lanes
        s.lbl(step); bindx(); s.facts(wh[1]); s.mask = a; s.whilemask = True; s.nofrz = asg - names
        for st in wh[2]: s.stmt(st)
        s.nofrz = set(); s.whilemask = False
        for k in asg: s.cur.pop(k, None)
        s.mask = None; s.e(f'store {T} {a}, ptr {act}'); s.jmp(head)
        # hand finished lanes to the consumer
        s.lbl(ret); s.cur = dict(base); bindx(); vl = s.op(f'load {T}, ptr {val}'); d = s.op(f'and {T} {vl}, {s.op(f"xor {T} {a}, {full}")}')
        s.mask = d; s.stmts(post[:-1], post[-1]); r = s.ex(post[-1][1][0]); x = s.bind[u]; sink(r, x if lo.c == 0 or not comp else s.arith('-', x, lo), d); s.mask = None
        s.br(left, fill, done); s.lbl(fill)
        free = s.op(f'xor {T} {a}, {full}')
        rk = s.call(f'<{W} x i{iw}>', f'llvm.masked.expandload.v{W}i{iw}', f'ptr {s.tab(iw)}', f'{T} {free}', f'<{W} x i{iw}> zeroinitializer')
        n = s.op(f'load i64, ptr {nx}'); nxv = s.op(f'add <{W} x i{iw}> {s.splat(f"i{iw}", n if iw == 64 else s.op(f"trunc i64 {n} to i32"))}, {rk}')
        s.e(f'store <{W} x i{iw}> {s.op(f"select {T} {free}, <{W} x i{iw}> {nxv}, <{W} x i{iw}> {x.r}")}, ptr {xp}')
        fc = s.call(f'i{W}', f'llvm.ctpop.i{W}', f'i{W} {s.op(f"bitcast {T} {free} to i{W}")}')
        s.e(f'store i64 {s.op(f"add i64 {n}, {fc if W == 64 else s.op(f"zext i{W} {fc} to i64")}")}, ptr {nx}')
        inr = s.op(f'icmp slt <{W} x i{iw}> {nxv}, {s.splat(f"i{iw}", Hx)}'); nv = s.op(f'and {T} {free}, {inr}')
        s.e(f'store {T} {s.op(f"or {T} {nv}, {a}")}, ptr {val}')
        s.cur = dict(base); start(nv); s.e(f'store {T} {s.op(f"or {T} {a}, {nv}")}, ptr {act}'); s.jmp(head)
        s.lbl(done); s.cur = dict(base)
    def tab(s, w):
        n = f'@iota.{s.W}.{w}'
        if n not in s.gname: s.gname[n] = 1; s.glob.append(f'{n} = private constant <{s.W} x i{w}> {s.iota(w)}, align 64')
        return n

    # ------------------------------------------------------------ reductions
    def red(s, x):
        k, gens, body = x[1], x[2], x[3]; key = ('acc', id(x)); W0 = s.W
        if len(gens) == 1 and gens[0][0] == 'each' and gens[0][2][0] == 'var' and body == ('var', gens[0][1]) and k in ('sum', 'count') and gens[0][2][1] in s.arrs and s.isbit(gens[0][2][1]):
            a = gens[0][2][1]; n = s.nelem(a); p = s.ptr(a); key = ('acc', id(x)); s.join(key, V('i', lo=0, hi=n)); s.put(key, const(0))   # popcount
            def pb(i):
                w = s.op(f'load i64, ptr {s.op(f"getelementptr i64, ptr {p}, i64 {i.r}")}'); s.put(key, s.arith('+', s.get(key), V('i', s.call('i64', 'llvm.ctpop.i64', f'i64 {w}'), 64, lo=0, hi=64)))
            s.for_i(const(0), const((n+63)//64), const(1), pb); r = s.get(key); r.lo, r.hi = 0, n; return r
        if k in ('any', 'all'): gens, body = (gens, body) if k == 'any' else (gens, ('un', 'not', body))
        arg = k.startswith('arg'); mm = 'max' if 'max' in k else 'min'
        rg = [g for g in gens if g[0] != 'if']
        if arg and len(rg) != 1: raise Err('argmax/argmin take one generator')
        # small constant ranges: unroll with constant indices
        if not arg and s.small(x) and (s.W and not s.dyn(body) or len(list(walk(body))) < 200 and all(g[0] == 'rng' for g in gens) and s.flat(gens, body)): return s.unroll(k, gens, body)
        # trip count bound for the accumulator range
        lanes = s.use_lanes(gens, body) and not (k in ('any', 'all'))
        s.lw = getattr(s, 'lw', 32)
        bk = ('best', id(x))
        def bounds(v):
            n = 1
            for g in rg:
                t = s.dry(lambda: s.trip(g)) if g[0] == 'rng' else None
                n *= max(t.hi, 0) if t is not None and t.k == 'i' else 1 << 62
            return max(1, min(n, 1 << 62))
        vec = lanes or W0; idv = {'sum': const(0), 'count': const(0), 'prod': const(1), 'any': const(0), 'all': const(0)}.get(k)
        def ident():
            if idv is not None: return idv
            t = s.vt.get(('body', id(x)), ('i', 0, 0))
            if t[0] == 'f': return const(float('-inf') if mm == 'max' else float('inf'))
            return const(t[1] if mm == 'max' else t[2])
        if arg: s.join(bk, const(0))
        def upd(v, idx, mask):
            if k in ('count', 'any', 'all'): v = s.boolv(v)
            if v.k == '0': return
            if v.k in 'AST': raise Err('reduction needs numbers')
            s.join(('body', id(x)), v)
            if s.W and mask is None and s.mask: mask = s.mask
            isv = bool(s.W)
            if k in ('sum', 'count', 'any', 'all', 'prod'):
                if mask and s.W: v = s.sel(V('b', mask, 1, True, 0, 1), v, idv) if not (v.k == 'b') else V('b', s.land(mask, s.tob(v, True)), 1, True, 0, 1)
                a = s.get(key, isv); r = s.arith('*' if k == 'prod' else '+', a if a.k != '0' else const(0), v, 8, FAST)
                if k != 'prod' and v.k != 'f':
                    n = bnd[0]; r.lo, r.hi = max(I64[0], min(0, v.lo*n)), min(I64[1], max(0, v.hi*n))
                if k in ('any', 'all'): r = V('i', r.r, r.w, r.v, 0, bnd[0], c=r.c)
                s.join(key, r); s.put(key, r, isv)
            else:
                a = s.get(key, isv)
                if arg:
                    c = s.cmp('>' if mm == 'max' else '<', v, a) if a.k != '0' else cbool(True); 
                    fst = s.get(('has', id(x)), isv); s.join(('has', id(x)), const(1)); c = s.boolv(s.arith('|', c, s.cmp('==', fst, const(0)))) if a.k != '0' else c
                    if mask: c = V('b', s.land(mask, s.tob(c, True)), 1, True, 0, 1)
                    s.join(bk, idx); s.put(bk, s.sel(c, idx, s.get(bk, isv)), isv); s.put(('has', id(x)), s.arith('|', fst, c), isv)
                    r = s.sel(c, v, a)
                else:
                    r = s.minmax(mm, a, v)
                    if mask and s.W: r = s.sel(V('b', mask, 1, True, 0, 1), r, a)
                q = V(r.k, r.r, r.w, r.v, v.lo, v.hi); s.join(key, q); s.put(key, r, isv)
        bnd = [bounds(None)]
        if arg: s.join(('has', id(x)), const(0))
        def init(vec):
            s.join(key, ident()); s.put(key, ident(), vec)
            if arg: s.put(bk, const(0), vec); s.put(('has', id(x)), const(0), vec)
        def result(v):
            r = s.get(bk if arg else key, v)
            if k == 'count' and r.k == 'i': r.lo = 0
            return s.boolv(r) if k == 'any' else V('b', s.op(f'xor {s.vty("i1", v)} {s.tob(s.boolv(r))}, {s.tob(cbool(True), v)}'), 1, v, 0, 1) if k == 'all' else r
        if lanes:
            lk = ('L', id(x)); info = s.lane.get(lk, (32, 1)); W = s.lane.get(('W', id(x)), 8)
            s.W, s.lw = W, info[0] if s.o.vb == 64 else min(info[0], 32); init(True); s.W = 0; n0 = len(s.out)
            W2 = s.lanes(lk, gens, body, upd); s.note(('W', id(x)), W2); s.W, s.lw = W2, info[0] if s.o.vb == 64 else min(info[0], 32)
            r = s.hreduce(k, key, bk, W2, ('has', id(x)))
            return r
        init(bool(s.W))
        gr = s.newgroup() if not s.W and k != 'any' and k != 'all' else None; og = s.group
        if gr: s.group = gr[0]
        si = s.insum; s.insum = k == 'sum'
        def body1(): 
            v = s.ex(body); upd(v, s.bind.get(rg[0][1]) if arg else None, None)
        lv = s.liveall; s.liveall = True
        if not s.W and not s.dyn(body): s.splitloops(gens, body1, None, gr[1] if gr else '', body)
        else: s.loops(gens, body1, None)
        s.liveall = lv; s.group = og; s.insum = si
        return result(bool(s.W))
    def newgroup(s):
        a = len(s.md); s.md.append(f'!{a} = distinct !{{}}'); s.md.append(f'!{a+1} = !{{!"llvm.loop.parallel_accesses", !{a}}}')
        s.md.append(f'!{a+2} = distinct !{{!{a+2}, !{a+1}}}'); return a, f', !llvm.loop !{a+2}'
    def hreduce(s, k, key, bk, W, has):
        r = s.get(key, True); ty, w = s.sty(key, True); T = s.vty(ty, True); lo, hi = r.lo, r.hi
        def fin(op, v, t, w, extra=''): return s.call(t, f'llvm.vector.reduce.{op}.v{W}{"f64" if t == "double" else t}', *([f'double {extra}'] if extra else []), f'{T} {v}')
        if k.startswith('arg'):
            mm = 'max' if 'max' in k else 'min'; h = s.boolv(s.get(has, True)); z = const((-1 if mm == 'max' else 1)*float('inf')) if ty == 'double' else const(s.vt[key][1] if mm == 'max' else s.vt[key][2])
            q = s.sel(h, r, z); b = fin(('f' if ty == 'double' else 's')+mm, q.r, ty, w)
            c = s.op(f'fcmp oeq {T} {q.r}, {s.splat(ty, b)}' if ty == 'double' else f'icmp eq {T} {q.r}, {s.splat(ty, b)}'); c = V('b', s.op(f'and <{W} x i1> {c}, {s.tob(h, True)}'), 1, True, 0, 1)
            ix = s.get(bk, True); it, iw = s.sty(bk, True); y = s.sel(c, V('i', s.cast(ix, iw), iw, True, ix.lo, ix.hi), const(ix.hi)); T = f'<{W} x i{y.w}>'
            v = V('i', fin('smin', y.r if y.v else s.cast(y, y.w, True), f'i{y.w}', y.w), y.w, lo=ix.lo, hi=ix.hi); s.W = 0; return v
        if ty == 'double':
            if k in ('sum', 'prod'):
                f = 'fadd' if k == 'sum' else 'fmul'; s.decl.add(f'declare double @llvm.vector.reduce.{f}.v{W}f64(double, {T})')
                v = s.op(f'call reassoc nsz contract double @llvm.vector.reduce.{f}.v{W}f64(double {flt(0 if k == "sum" else 1)}, {T} {r.r})')
            else: v = fin('f'+k, r.r, 'double', 64)
            s.W = 0; return V('f', v, 64)
        v = fin({'sum': 'add', 'count': 'add', 'prod': 'mul', 'max': 'smax', 'min': 'smin'}[k], r.r, ty, w); s.W = 0
        return V('i', v, w, lo=0 if k == 'count' else lo, hi=hi)

    def unroll(s, k, gens, body):
        mm = 'max' if 'max' in k else 'min'; acc = [None]; sv = dict(s.bind)
        def go(gs, conds):
            if not gs:
                v = s.ex(body)
                if k in ('count', 'any', 'all'): v = s.boolv(v)
                for c in conds: v = s.sel(c, v, const(0) if k in ('sum', 'count', 'any', 'all') else const(1) if k == 'prod' else V('0'))
                if v.k == '0': return
                if k in ('max', 'min') and conds: raise Err('filtered min/max over a constant range')
                a = acc[0]
                acc[0] = v if a is None else s.arith('+', a, v, 8, FAST) if k in ('sum', 'count') else s.arith('*', a, v) if k == 'prod' else s.arith('|', a, v) if k in ('any', 'all') else s.minmax(mm, a, v)
                return
            g = gs[0]
            if g[0] == 'if':
                c = s.boolv(s.ex(g[1]))
                if c.c is not None: return go(gs[1:], conds) if c.c else None
                return go(gs[1:], conds+[c])
            lo, hi, st = s.extent(g)
            for i in range(int(lo.c), int(hi.c), int(st.c)): s.bind[g[1]] = const(i); go(gs[1:], conds)
        go(gens, []); s.bind = sv; r = acc[0] or const(1 if k == 'prod' else 0)
        if k == 'any': return s.boolv(r)
        if k == 'all':
            b = s.boolv(r); return cbool(not b.c) if b.c is not None else V('b', s.op(f'xor {s.vty("i1", b.v)} {b.r}, {s.tob(cbool(True), b.v)}'), 1, b.v, 0, 1)
        return r

    # ------------------------------------------------------------ comprehensions
    def splitloops(s, gens, body, on_index, md, ast, lane=None):
        """peel the borders of the innermost loop when the body wraps indices with (x+c)%n"""
        ls = [i for i, g in enumerate(gens) if g[0] != 'if']; li = ls[-1]; g = gens[li]
        if g[0] != 'rng' or li != len(gens)-1: return s.loops(gens, body, on_index, md)
        lo, hi, st = s.dry(lambda: s.extent(g))
        if not any(n[0] == 'bin' and n[1] == '%' for n in walk(ast)):
            if lane and lo.c == 0 and hi.c is not None and hi.c >= 64 and st.c == 1: return s.loops(gens[:li], lambda: lane(g, lo, hi), on_index)
            return s.loops(gens, body, on_index, md)
        if lo.c != 0 or hi.c is None or st.c != 1: return s.loops(gens, body, on_index, md)
        n = hi.c; ow = s.wraps; s.wraps = [g[1], 0, 0, n]
        def probe():
            s.loops(gens[:li], lambda: (s.bind.__setitem__(g[1], V('i', '%probe', 64, lo=0, hi=n-1, lin=(g[1], 0, 0))), on_index.append(const(0)) if on_index is not None else 0, body(), on_index.pop() if on_index is not None else 0), on_index)
        s.dry(probe); w = s.wraps; s.wraps = ow; L, R = w[1], w[2]
        if L+R == 0 or L+R >= n or L+R > 64: return s.loops(gens, body, on_index, md)
        def part(i):
            s.bind[g[1]] = i
            if on_index is not None: on_index.append(i)
            body()
            if on_index is not None: on_index.pop()
        def inner():
            sv = dict(s.bind)
            def edge(e): part(s.sel(s.cmp('<', e, const(L)), V('i', e.r, 64, lo=0, hi=n-1), s.arith('+', e, const(n-L-R), 64)))
            if lane and n-L-R >= 64: lane(g, const(L), const(n-R))
            else: s.for_i(const(L), const(n-R), const(1), part, md)
            s.bind = dict(sv); s.for_i(const(0), const(L+R), const(1), edge); s.bind = sv
        s.loops(gens[:li], inner, on_index)

    def comp(s, a, x):
        gens, body = x[1], x[2]; rg = [g for g in gens if g[0] != 'if']
        if any(g[0] != 'rng' for g in gens):
            return s.append(a, gens, body)
        dv = [s.trip(g) for g in rg]
        if any(d.k == '0' for d in dv): dv = [d if d.k != '0' else const(1) for d in dv]
        cd = [d.c for d in dv]
        s.ajoin(a, dims=cd)
        if len(cd) > 1:                                                 # keep extents in slots: they are used inside the loops
            for i, d in enumerate(dv):
                if d.c is None: kk = ('ext', id(x), i); s.join(kk, d); s.put(kk, d); dv[i] = s.get(kk)
        alt = a in s.mut; p = s.alloc_dims(a, dv, alt); s.cursor = []
        def lin(ix):
            r = ix[0]
            for d in range(1, len(ix)): r = s.arith('+', s.arith('*', r, dv[d], 64), ix[d], 64)
            return r
        if s.isbit(a): s.bits(a, p, rg[0], body, dv[0])
        elif s.tileable(gens, body, dv): s.tile(a, ('T', id(x)), gens, body, lin, p)
        elif s.use_lanes(gens, body):
            def sink(v, i, mask):
                s.ajoin(a, v); s.mask = mask; s.astore(a, lin(s.cursor + [i]), v, p)
            s.lanes(('L', id(x)), gens, body, sink, True)
        else:
            gr = s.newgroup(); og = s.group; s.group = gr[0]; lv = s.liveall; s.liveall = True
            def b1():
                v = s.ex(body); s.ajoin(a, v)
                if v.k != '0': s.astore(a, lin(s.cursor), v, p)
            def sink(v, i, mask):
                s.ajoin(a, v); s.mask = mask; s.astore(a, lin(s.cursor + [i]), v, p)
            def lane(g, lo, hi): s.lanes(('N', id(x)), [g], body, sink, True, (lo, hi))
            nar = s.o.vb >= 16 and not s.o.check and s.arrs[a].ek == 'i' and s.aty(a)[1] <= 16 and s.lanable(body) and not s.dyn(body) and any(n[0] == 'idx' for n in walk(body)) and all(s.arrs[n[1][1]].ek == 'i' and s.aty(n[1][1])[1] <= 16 for n in walk(body) if n[0] == 'idx' and n[1][0] == 'var' and n[1][1] in s.arrs and s.arrs[n[1][1]].dims)
            s.splitloops(gens, b1, s.cursor, '' if s.dyn(body) else gr[1], body, lane if nar else None); s.group = og; s.liveall = lv
        s.setdims(a, dv)
        if alt:
            P, Q = s.aslot(a, 'p', 'ptr'), s.aslot(a, 'q', 'ptr'); x, y = s.op(f'load ptr, ptr {P}'), s.op(f'load ptr, ptr {Q}'); s.e(f'store ptr {y}, ptr {P}'); s.e(f'store ptr {x}, ptr {Q}')
            if not s.static(a):
                C, D = s.aslot(a, 'cp'), s.aslot(a, 'cq'); s.zero_init(C, 'i64 0'); x, y = s.op(f'load i64, ptr {C}'), s.op(f'load i64, ptr {D}'); s.e(f'store i64 {y}, ptr {C}'); s.e(f'store i64 {x}, ptr {D}')
    def tileable(s, gens, body, dv):
        if len(gens) < 2 or body[0] != 'red' or body[1] != 'sum' or not s.use_lanes(gens, body): return False
        if any(g[0] != 'rng' or g[4] != ('num', 1) or g[2] != ('num', 0) for g in gens[-2:]) or len(body[2]) != 1 or body[2][0][0] != 'rng': return False
        u = {g[1] for g in gens[-2:]}
        if any(n[0] == 'var' and n[1] in u for n in walk(body[2])) or s.dyn(body[3]) or any(n[0] == 'block' for n in walk(body[3])): return False
        if all(d.c is not None and d.c >= 64 for d in dv[-2:]): return True
        if not s.maytile or any(d.c is not None and d.c < 64 for d in dv[-2:]): return False
        s.dyntile = [g for g, d in zip(gens[-2:], dv[-2:]) if d.c is None]; return True          # sizes known at run time only: kernel.py checks them in front
    maytile = False; dyntile = ()
    def tile(s, a, key, gens, body, lin, p):
        """R rows x K vectors of accumulators live in registers while the contraction index runs"""
        gi, gj = gens[-2:]; gk = body[2][0]; info = s.lane.get(key, (32, 0)); W = s.o.vb*8//info[0]*(4 if s.o.vb == 64 else 2); R = 6; bk = ('tacc', id(body))
        s.join(bk, const(0))
        def nest():
            sv = dict(s.bind); n, m = s.trip(gi), s.trip(gj); nR, mW = s.arith('-', n, const(R), 64), s.arith('-', m, const(W), 64)
            def block(j, i):
                j = s.minmax('min', j, mW); i = s.minmax('min', i, nR)
                s.W, s.lw, s.maxw, s.vecset, s.mask, s.padded = W, info[0], 32, set(), None, False
                js = V('i', None, 0, True, 0, max(m.hi-1, 0), st=1, base=j); ii = [s.arith('+', i, const(r), 64) for r in range(R)]
                ty, w = s.sty(bk, True); T = s.vty(ty, True); ps = [s.slot(f'%ta{r}.{id(body)}', T) for r in range(R)]
                for q in ps: s.e(f'store {T} zeroinitializer, ptr {q}')
                s.bind[gj[1]] = js; lo, hi, st = s.extent(gk); tn = s.trip_hi(gk)
                def step(k):
                    s.bind[gk[1]] = k
                    for r in range(R):
                        s.bind[gi[1]] = ii[r]; v = s.ex(body[3])
                        if v.k == '0': continue
                        o = s.op(f'load {T}, ptr {ps[r]}'); f = V('f', o, 64, True) if ty == 'double' else V('i', o, w, True, *s.vt[bk][1:])
                        z = s.arith('+', f, v, 8, FAST)
                        if v.k != 'f': z.lo, z.hi = max(I64[0], min(0, v.lo*tn)), min(I64[1], max(0, v.hi*tn))
                        s.join(bk, z); s.e(f'store {T} {s.tof(z, True) if ty == "double" else s.cast(z, w, True)}, ptr {ps[r]}')
                s.insum = True; s.for_i(lo, hi, st, step); s.insum = False
                for r in range(R):
                    o = s.op(f'load {T}, ptr {ps[r]}'); v = V('f', o, 64, True) if ty == 'double' else V('i', o, w, True, *s.vt[bk][1:])
                    s.ajoin(a, v); s.astore(a, lin(s.cursor + [ii[r], js]), v, p)
                mw = s.maxw; s.W = 0; s.vecset = set(); s.note(key, (max(mw, info[0]), 0))
            s.for_i(const(0), m, const(W), lambda j: s.for_i(const(0), n, const(R), lambda i: block(j, i))); s.bind = sv
        s.loops(gens[:-2], nest, s.cursor)
    def trip_hi(s, g):
        t = s.dry(lambda: s.trip(g)); return max(1, t.hi)
    def bits(s, a, p, g, body, n):
        """fill a bitset 64 items at a time"""
        N = n.c; lo, _, _ = s.extent(g); s.ajoin(a, s.dry(lambda: (s.bind.__setitem__(g[1], V('i', '%q', 64, lo=0, hi=N)), s.boolv(s.ex(body)))[1]))
        def b(w):
            s.W, s.lw, s.maxw, s.vecset, s.mask, s.padded = 64, 32, 32, set(), None, False; i = s.arith('*', w, const(64), 64)
            s.bind[g[1]] = V('i', None, 0, True, 0, max(0, N-1), st=1, base=s.arith('+', i, lo, 64)); v = s.tob(s.boolv(s.ex(body)), True)
            s.W = 0; s.e(f'store i64 {s.op(f"bitcast <64 x i1> {v} to i64")}, ptr {s.op(f"getelementptr i64, ptr {p}, i64 {w.r}")}')
        if not s.lanable(body): raise Err('bitset initialiser too complex')
        s.for_i(const(0), const((N+63)//64), const(1), b)
        if N % 64:
            q = s.op(f'getelementptr i64, ptr {p}, i64 {N//64}'); m = (1 << (N % 64))-1; m = m-(1 << 64) if m >> 63 else m
            s.e(f'store i64 {s.op(f"and i64 {s.op(f"load i64, ptr {q}")}, {m}")}, ptr {q}')
    def append(s, a, gens, body):
        s.ajoin(a, dims=[None]); ty, w, _ = s.aty(a); P = s.aslot(a, 'p', 'ptr'); n = s.aslot(a, 'n0'); s.e(f'store i64 0, ptr {n}')
        s.e(f'store ptr {s.call("ptr", "rt_open")}, ptr {P}')
        def b():
            v = s.ex(body); s.ajoin(a, v); i = s.op(f'load i64, ptr {n}')
            if v.k != '0': s.astore(a, V('i', i, 64, lo=0, hi=1 << 40), v, s.op(f'load ptr, ptr {P}'))
            s.e(f'store i64 {s.op(f"add i64 {i}, 1")}, ptr {n}')
        s.loops(gens, b, None); s.call('void', 'rt_close', f'i64 {s.op(f"mul i64 {s.op(f"load i64, ptr {n}")}, {w//8 or 1}")}')

    # ------------------------------------------------------------ recurrences
    def growth(s, x, a, steps):
        """bound |x| when |a[..]| <= B : returns (c, base) with |x| <= max(B + c, base)   or None"""
        k = x[0]
        if not any(n[0] == 'idx' and n[1] == ('var', a) for n in walk(x)):
            v = s.ex(x); return None if v.k not in 'ib' else (None, max(abs(v.lo), abs(v.hi)))
        if k == 'idx': return (0, 0)
        if k == 'bin' and x[1] in '+-':
            l, r = s.growth(x[2], a, steps), s.growth(x[3], a, steps)
            if l is None or r is None or (l[0] is not None and r[0] is not None): return None
            if l[0] is None: l, r = r, l
            return (l[0]+r[1], l[1]+r[1] if l[1] else 0)
        if k in ('nary', 'cond'):
            if k == 'nary' and x[1] not in ('min', 'max'): return None
            if k == 'cond':
                if any(n[0] == 'idx' and n[1] == ('var', a) for n in walk(x[1])): return None    # decided by the cells themselves
                c = s.boolv(s.ex(x[1]))
                if c.c is not None: return s.growth(x[2] if c.c else x[3], a, steps)
            g = [s.growth(q, a, steps) for q in (x[2] if k == 'nary' else x[2:4])]
            if None in g: return None
            cs = [q[0] for q in g if q[0] is not None]; return (max(cs) if cs else None, max(q[1] for q in g))
        return None

    def recurrence(s, a, x):
        gens, body = x[1], x[2]
        if any(g[0] != 'rng' or g[2] != ('num', 0) or g[4] != ('num', 1) for g in gens): raise Err('a recurrence needs plain ranges starting at 0')
        dv = [s.trip(g) for g in gens]; refs = [n[2] for n in walk(body) if n[0] == 'idx' and n[1] == ('var', a)]
        def off(ix):
            o = []
            for g, q in zip(gens, ix):
                if q == ('var', g[1]): o.append(0)
                elif q[0] == 'bin' and q[1] == '-' and q[2] == ('var', g[1]) and q[3] == ('num', 1): o.append(1)
                else: return None
            return tuple(o)
        if len(gens) == 2 and not s.o.check and a in s.last and s.uses[a] == len(refs)+len(s.last[a]) and all(off(r) in ((0, 1), (1, 0), (1, 1)) for r in refs):
            def isf(i, j):
                sb = dict(s.bind); s.bind[gens[0][1]], s.bind[gens[1][1]] = i, j; s.recur = (a, lambda ix: V('i', '%q', 32, lo=0, hi=1)); v = s.dry(lambda: s.ex(body)); s.recur = None; s.bind = sb; return v.k == 'f'
            any1 = lambda: V('i', '%q', 64, lo=1, hi=1 << 20); fl = isf(any1(), any1()) or isf(const(0), any1()) or isf(any1(), const(0))
            return s.wavefront(a, gens, body, dv, off) if not fl and s.o.vb >= 16 and s.lanable(body) and not s.dyn(body) else s.rolling(a, gens, body, dv, off)
        s.ajoin(a, dims=[d.c for d in dv]); p = s.alloc_dims(a, dv); s.setdims(a, dv); s.cursor = []
        def b():
            v = s.ex(body); s.ajoin(a, v)
            if v.k != '0': s.astore(a, s.linear(a, s.cursor), v)
        s.loops(gens, b, s.cursor)

    def rolling(s, a, gens, body, dv, off):
        """2-D recurrence without SIMD: one row instead of the whole table, border tests peeled off"""
        gi, gj = gens; I, J = gi[1], gj[1]; s.ajoin(a, V('i', lo=0, hi=0), [1, 1]); ck = ('cell', id(body)); s.join(ck, const(0)); sb = dict(s.bind); one = const(1)
        for i, d in enumerate(dv):
            kk = ('wv', id(body), i); s.join(kk, d); s.put(kk, d); dv[i] = s.get(kk) if d.c is None else d; dv[i].hi = min(dv[i].hi, 1 << 31)
        n, m = dv; ty, w = s.sty(ck, False); al = f'align {w//8}'; hiJ = max(m.hi-1, 0)
        res = s.aslot(a, 'last'); row = s.call('ptr', 'rt_alloc', f'i64 {s.op(f"mul i64 {s.cast(m, 64)}, {w//8}")}'); at = lambda j: s.op(f'getelementptr {ty}, ptr {row}, i64 {s.cast(j, 64)}')
        diag, left = s.slot(f'%dg.{a}', ty), s.slot(f'%lf.{a}', ty); ld = lambda p: s.op(f'load {ty}, ptr {p}, {al}'); val = lambda r: V('f', r, 64) if ty == 'double' else V('i', r, w, False, *s.vt[ck][1:])
        def above1(up):
            if up is None: raise Err('the first row reads a row above it')
            return up
        def cell(i, j, above):
            s.bind[I], s.bind[J] = i, j; q = at(j); up = ld(q) if above else None
            s.recur = (a, lambda ix: val({(1, 0): lambda: above1(up), (0, 1): lambda: ld(left), (1, 1): lambda: ld(diag)}[off(ix)]())); v = s.ex(body); s.recur = None; s.join(ck, v)
            r = s.tof(v) if ty == 'double' else s.cast(v, w); s.e(f'store {ty} {r}, ptr {q}, {al}'); s.e(f'store {ty} {r}, ptr {left}, {al}')
            if above: s.e(f'store {ty} {up}, ptr {diag}, {al}')
        def line(i, above):
            cell(i, const(0), above)
            if m.hi > 1: s.for_i(one, m, one, lambda j: cell(i, V('i', j.r, 64, lo=1, hi=max(1, hiJ)), above))
        line(const(0), False); s.for_i(one, n, one, lambda i: line(V('i', i.r, 64, lo=1, hi=max(1, n.hi-1)), True)); s.bind = sb
        r = ld(at(s.arith('-', m, one, 64)))
        if ty == 'double': s.e(f'store double {r}, ptr {res}'); s.wvf = getattr(s, 'wvf', set()) | {a}
        else: s.e(f'store i64 {s.cast(V("i", r, w, lo=s.vt[ck][1], hi=s.vt[ck][2]), 64)}, ptr {res}')
        s.wv[a] = res
    def wavefront(s, a, gens, body, dv, off):
        """2-D recurrence of which only the last element is needed: sweep anti-diagonals with SIMD,
        keep three diagonals, choose 16 or 32 bit cells from a growth bound"""
        gi, gj = gens; I, J = gi[1], gj[1]; A = s.ajoin(a, V('i', lo=I64[0], hi=I64[1]), [1, 1]); A.wave = 1
        for i, d in enumerate(dv):
            kk = ('wv', id(body), i); s.join(kk, d); s.put(kk, d); dv[i] = s.get(kk) if d.c is None else d; dv[i].hi = min(dv[i].hi, 1 << 31)
        n, m = dv; sm = s.arith('+', n, m, 64); hiI, hiJ = max(n.hi-1, 0), max(m.hi-1, 0)
        def at(i, j, f):
            sb = dict(s.bind); s.bind[I], s.bind[J] = i, j; r = s.dry(f); s.bind = sb; return r
        idx = lambda lo, hi: V('i', '%q', 64, lo=lo, hi=max(lo, hi))
        def bound(cap):
            """bound of all cells for n+m <= cap: border values plus growth per step; None if unknown"""
            I1, J1 = min(hiI, cap), min(hiJ, cap); g = [at(*q, lambda: s.growth(body, a, cap)) for q in ((const(0), idx(0, J1)), (idx(0, I1), const(0)), (idx(1, I1), idx(1, J1)))]
            if None in g or g[0][0] is not None or g[1][0] is not None: return None
            return (g[2][0] or 0)*(cap+2)+max(q[1] for q in g)
        inner = at(idx(1, hiI), idx(1, hiJ), lambda: s.growth(body, a, 0))
        def low(i, j):
            s.recur = (a, lambda ix: V('i', '%q', 32, lo=0, hi=1 << 20)); v = at(i, j, lambda: s.ex(body)); s.recur = None; return v.k in 'ib' and v.lo >= 0
        # cells only shifted and compared with each other, never negative: store them offset by 32000 to use all 16 bits
        shift = inner is not None and inner[1] == 0 and inner[0] is not None and low(idx(1, hiI), idx(1, hiJ)) and low(const(0), idx(0, hiJ)) and low(idx(0, hiI), const(0))
        def limit(cap):
            lo, hi = 0, cap
            while lo < hi:
                mid = (lo+hi+1)//2; b = bound(mid); lo, hi = (mid, hi) if b is not None and b < cap else (lo, mid-1)
            return lo
        end = s.lab(); res = s.aslot(a, 'last')
        for w, l, bias in ((16, limit(64000 if shift else 32000), 32000 if shift else 0), (32, limit((1 << 31)-(1 << 20)), 0), (64, None, 0)):
            if l is not None and l < 8: continue
            c = s.cmp('<=', sm, const(l)) if l is not None else cbool(True)
            if c.c == 0: continue
            y, z = s.lab(), s.lab(); s.br(s.tob(c), y, z); s.lbl(y)
            s.wave(a, w, body, I, J, n, m, off, res, hiI if l is None else min(hiI, l), hiJ if l is None else min(hiJ, l), bias); s.jmp(end); s.lbl(z)
            if c.c: break
        s.jmp(end); s.lbl(end); s.wv[a] = res

    def wave(s, a, w, body, I, J, n, m, off, res, hiI, hiJ, bias):
        W = s.o.vb*8//w; B = {16: 32700, 32: (1 << 31)-(1 << 10), 64: I64[1]}[w]; ty = f'i{w}'; one = const(1); H = const(2048); al = f'align {w//8}'; sb = dict(s.bind)
        N1 = V('i', s.op(f'add i64 {s.cast(n, 64)}, -1'), 64, lo=0, hi=hiI); M = V('i', s.cast(m, 64), 64, lo=1, hi=hiJ+1)
        new = lambda k: s.call('ptr', 'rt_alloc', f'i64 {s.op(f"mul i64 {s.cast(k, 64)}, {w//8}")}'); row = new(M)
        bufs = [s.slot(f'%d{j}.{w}.{a}', 'ptr') for j in range(3)]
        for b in bufs: s.e(f'store ptr {new(s.arith("+", H, one))}, ptr {b}')
        el = lambda p, i: s.op(f'getelementptr {ty}, ptr {p}, i64 {s.cast(i, 64)}')
        def border(i, j):
            s.bind[I], s.bind[J] = i, j; v = s.ex(body); return s.cast(s.arith('-', v, const(bias)) if bias else v, w)
        def first(j): s.e(f'store {ty} {border(const(0), V("i", j.r, 64, lo=0, hi=hiJ))}, ptr {el(row, j)}, {al}')
        s.for_i(const(0), M, one, first)
        def strip(q):                                       # rows q+1 .. q+h; the row above comes from / goes back to row[]
            h = s.minmax('min', H, s.arith('-', N1, q, 64)); h = V('i', s.cast(h, 64), 64, lo=1, hi=2048)
            def diag(t):
                p = [s.op(f'load ptr, ptr {b}') for b in bufs]                      # this, previous, before previous diagonal
                x, y = s.lab(), s.lab(); s.br(s.op(f'icmp slt i64 {t.r}, {M.r}'), x, y); s.lbl(x); s.e(f'store {ty} {s.op(f"load {ty}, ptr {el(row, t)}, {al}")}, ptr {p[0]}, {al}'); s.jmp(y); s.lbl(y)
                L = s.minmax('max', s.arith('+', s.arith('-', t, M, 64), one, 64), one); L = V('i', s.cast(L, 64), 64, lo=1, hi=2048)
                E = s.minmax('min', s.arith('+', h, one, 64), t); E = V('i', s.cast(E, 64), 64, lo=0, hi=2049)
                def block(r):
                    s.W, s.lw, s.maxw, s.vecset, s.mask, s.padded = W, w, w, set(), None, True
                    s.bind[I] = V('i', None, 0, True, 1, max(1, hiI), st=1, base=s.arith('+', q, r, 64)); s.bind[J] = V('i', None, 0, True, 1, max(1, hiJ), st=-1, base=s.arith('-', t, r, 64))
                    def ref(ix):
                        o = off(ix); g = el(p[2] if o == (1, 1) else p[1], s.arith('-', r, const(o[0]), 64)); return V('i', s.op(f'load <{W} x {ty}>, ptr {g}, {al}'), w, True, -B, B)
                    s.recur = (a, ref); v = s.ex(body); s.recur = None; s.e(f'store <{W} x {ty}> {s.cast(v, w, True)}, ptr {el(p[0], r)}, {al}'); s.W = 0; s.padded = False
                s.for_i(L, E, const(W), block, s.nounroll())
                x, y = s.lab(), s.lab(); s.br(s.op(f'and i1 {s.op(f"icmp sgt i64 {t.r}, 0")}, {s.op(f"icmp sle i64 {t.r}, {h.r}")}'), x, y); s.lbl(x)
                s.e(f'store {ty} {border(V("i", s.op(f"add i64 {q.r}, {t.r}"), 64, lo=0, hi=hiI), const(0))}, ptr {el(p[0], t)}, {al}'); s.jmp(y); s.lbl(y)
                x, y = s.lab(), s.lab(); s.br(s.op(f'icmp sge i64 {t.r}, {h.r}'), x, y); s.lbl(x)
                s.e(f'store {ty} {s.op(f"load {ty}, ptr {el(p[0], h)}, {al}")}, ptr {el(row, s.arith("-", t, h, 64))}, {al}'); s.jmp(y); s.lbl(y)
                for g, b in zip((p[2], p[0], p[1]), bufs): s.e(f'store ptr {g}, ptr {b}')
            s.for_i(const(0), s.arith('+', h, M, 64), one, diag)
        s.for_i(const(0), N1, H, strip); s.bind = sb
        r = s.op(f'load {ty}, ptr {el(row, s.arith("-", M, one, 64))}, {al}'); s.e(f'store i64 {s.op(f"add i64 {s.op(f"sext {ty} {r} to i64" if w < 64 else f"add i64 {r}, 0")}, {bias}")}, ptr {res}')

    # ------------------------------------------------------------ statements
    def stmts(s, b, tail=None):
        """statement list; knows which variables stay live after a loop"""
        for i, st in enumerate(b):
            nf = s.nofrz
            if st[0] == 'while' and s.W and not s.liveall:
                rest = {n[1] for n in walk([b[i+1:], tail]) if n[0] == 'var'}; s.nofrz = nf | (set(assigned([st])) - rest)
            s.stmt(st); s.nofrz = nf
    def isarr(s, e):
        k = e[0]
        if k == 'block': return s.isarr(e[1][-1][1][0])
        return k in ('comp', 'lit') or k == 'slice' or k == 'stream' and e[1] != 'arg' or k == 'fn' and e[1] == 'sort' or k == 'var' and e[1] in s.arrs
    def stmt(s, st, top=False):
        k = st[0]
        if k == 'set':
            ns, es = st[1], st[2]
            if len(es) == 1 and len(ns) > 1 and es[0][0] == 'stream':
                for n in ns:
                    if es[0][1] == 'ints': s.store(n, V('i', s.call('i64', 'rt_int1'), 64, lo=I64[0], hi=I64[1])); continue
                    s.ajoin(n, dims=[None], bytes=True); s.call('void', 'rt_keep', f'i32 {int(es[0][1] == "lines")}', f'ptr {s.aslot(n, "p", "ptr")}', f'ptr {s.aslot(n, "n0")}')
                return
            if len(ns) == 1 and s.isarr(es[0]):
                if s.W: raise Err('array assignment inside a parallel block')
                return s.aset(ns[0], es[0])
            if any(s.isarr(e) for e in es): 
                for n, e in zip(ns, es): s.aset(n, e) if s.isarr(e) else s.store(n, s.ex(e))
                return
            vs = [s.ex(e) for e in es]
            for n, v in zip(ns, vs):
                if v.k == 'A': s.aset(n, ('var', v.arr))
                elif v.k != '0': s.store(n, v)
            return
        if k == 'setix':
            a = st[1][1] if st[1][0] == 'var' else None
            if a is None or a not in s.arrs or s.arrs[a].dims is None:
                if s.round > 3: raise Err('indexed assignment needs an array variable')
                s.ex(st[4]); return
            if s.W: raise Err('indexed assignment inside a parallel block')
            if len(st[2]) != len(s.arrs[a].dims): raise Err('wrong number of indices')
            ix = [s.ixval(a, d, q) for d, q in enumerate(st[2])]; v = s.ex(st[4])
            if st[3]:
                o = s.aload(a, ix); v = s.arith(st[3], o, v)
            s.ajoin(a, v)
            if v.k != '0': s.astore(a, s.linear(a, ix), v)
            return
        if k == 'expr':
            if s.W or s.isrec: 
                for e in st[1]: s.ex(e)
                return
            return s.show(st[1])
        asg = set(assigned(st[2]) + (assigned(st[3]) if k == 'if' else []))
        lv = s.liveall
        if k == 'if':
            c = s.boolv(s.ex(st[1])); base = dict(s.cur)
            if c.c is not None:
                s.stmts(st[2] if c.c else st[3])
                if c.c: s.dry(lambda: s.stmts(st[3]))
                return
            if s.W:
                m = s.mask; q = s.tob(c, True)
                s.facts(st[1]); s.mask = s.land(m, q); wm = s.whilemask; s.whilemask = True; s.liveall = True; s.stmts(st[2]); s.cur = {a: b for a, b in base.items() if a not in asg}
                if st[3]: s.facts(st[1], False); s.mask = s.land(m, s.op(f'xor <{s.W} x i1> {q}, {s.tob(cbool(True), True)}')); s.stmts(st[3])
                s.mask = m; s.whilemask = wm; s.liveall = lv
            else:
                A, B, E = s.lab(), s.lab(), s.lab(); s.br(c.r, A, B); s.lbl(A); s.facts(st[1]); s.stmts(st[2]); s.jmp(E); s.lbl(B)
                s.cur = dict(base); s.facts(st[1], False); s.stmts(st[3]); s.jmp(E); s.lbl(E)
            s.cur = {a: b for a, b in base.items() if a not in asg}; return
        base = {a: b for a, b in s.cur.items() if a not in asg}; s.cur = dict(base)
        if k == 'while':
            h, b, e = s.lab(), s.lab(), s.lab()
            if s.W:
                m0, wm = s.mask, s.whilemask; T = f'<{s.W} x i1>'; p = s.slot(f'%wm{s.t}', T); s.e(f'store {T} {s.land(m0, s.tob(s.boolv(s.ex(st[1])), True))}, ptr {p}'); s.jmp(h); s.lbl(h)
                a = s.op(f'load {T}, ptr {p}'); s.br(s.call('i1', f'llvm.vector.reduce.or.v{s.W}i1', f'{T} {a}'), b, e); s.lbl(b)
                s.mask = a; s.whilemask = True; s.liveall = True; s.facts(st[1]); s.stmts(st[2]); s.cur = dict(base)
                s.e(f'store {T} {s.land(a, s.tob(s.boolv(s.ex(st[1])), True))}, ptr {p}'); s.jmp(h); s.lbl(e); s.mask, s.whilemask, s.liveall = m0, wm, lv; s.cur = dict(base); s.facts(st[1], False) if not s.W else 0; return
            s.jmp(h); s.lbl(h); c = s.boolv(s.ex(st[1])); s.br(s.tob(c), b, e); s.lbl(b); s.facts(st[1]); s.liveall = True; s.stmts(st[2]); s.jmp(h); s.lbl(e)
            s.liveall = lv; s.cur = dict(base); s.facts(st[1], False); return
        if k == 'for':
            if s.W: raise Err('for inside a parallel block')
            s.liveall = True
            it = s.constnest(st[1]) if len(list(walk(st[2]))) <= 400 else None
            if it is not None and len(it)*len(list(walk(st[2]))) <= 2500 and not s.heavy(it, st[2]):
                sv = dict(s.bind); todo = st[2]; ren = [{} for _ in it]
                if s.o.vb >= 16 and not s.o.check: todo = s.packed(it, st[2], asg, ren)
                for ix, rn in zip(it, ren):
                    s.bind.update(ix); s.stmts(s.rename(todo, rn))
                for a, b in (ren[-1].items() if it else ()):
                    if a not in s.arrs: s.stmt(('set', [a], [('var', b)]))
                s.bind = sv; s.liveall = lv
                for q in asg: s.cur.pop(q, None)
                return
            def body():
                for q in asg: s.cur.pop(q, None)
                s.stmts(st[2])
                for q in asg: s.cur.pop(q, None)
            s.loops(st[1], body, None); s.liveall = lv; s.cur = dict(base); return
        raise Err(k)

    def show(s, es):
        for n, x in enumerate(es):
            if n: s.call('void', 'rt_char', 'i32 32')
            v = s.ex(x)
            if v.k == '0': continue
            if v.k == 'S': s.call('void', 'rt_str', f'ptr {v.r}', f'i64 {v.n}')
            elif v.k == 'f': s.call('void', 'rt_flt', f'double {s.tof(v)}')
            elif v.k in 'ib': s.call('void', 'rt_num', f'i64 {s.cast(v, 64)}')
            elif v.k == 'T': s.call('void', 'rt_table', f'i64 {v.r}'); return
            elif v.k == 'A':
                a = v.arr; A = s.arrs[a]
                if A.dims is None: continue
                if A.bytes: s.call('void', 'rt_str', f'ptr {s.ptr(a)}', f'i64 {s.cast(s.dim(a, 0), 64)}'); continue
                dims = [s.dim(a, d) for d in range(len(A.dims))]
                def row(f, m):
                    def el(i):
                        c, d = s.lab(), s.lab(); s.br(s.op(f'icmp ne i64 {i.r}, 0'), c, d); s.lbl(c); s.call('void', 'rt_char', 'i32 32'); s.jmp(d); s.lbl(d)
                        e = f(i); s.call('void', 'rt_flt', f'double {s.tof(e)}') if e.k == 'f' else s.call('void', 'rt_num', f'i64 {s.cast(e, 64)}')
                    s.for_i(const(0), m, const(1), el)
                if len(dims) == 1: row(lambda i: s.aload(a, [i]), dims[0])
                elif len(dims) == 2:
                    def rows(j):
                        c, d = s.lab(), s.lab(); s.br(s.op(f'icmp ne i64 {j.r}, 0'), c, d); s.lbl(c); s.call('void', 'rt_char', 'i32 10'); s.jmp(d); s.lbl(d); row(lambda i: s.aload(a, [j, i]), dims[1])
                    s.for_i(const(0), dims[0], const(1), rows)
                else: raise Err('cannot print arrays with more than 2 dimensions')
        s.call('void', 'rt_char', 'i32 10')
