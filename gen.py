"""Mote 2 code generation: typed AST -> LLVM IR"""
import re, struct as pystruct
from parse import N, Err, walk
from infer import F, C, show, REF, PSEUDO
from kernel import kernel, work

CMPI = {'==': 'eq', '!=': 'ne', '<': 'slt', '<=': 'sle', '>': 'sgt', '>=': 'sge'}
CMPF = {'==': 'oeq', '!=': 'une', '<': 'olt', '<=': 'ole', '>': 'ogt', '>=': 'oge'}
FAST = 'reassoc nsz contract'                     # only inside reductions, whose order is unspecified
ALLOC = {'str', 'chr', 'split', 'join', 'replace', 'upper', 'lower', 'sort', 'rev', 'copy', 'keys', 'vals', 'read', 'bytes', 'env', 'exepath'}
def fl(x): return '0x%016X' % pystruct.unpack('<Q', pystruct.pack('<d', float(x)))[0]

class V:
    """value: k in i b(i1) f S h(reference) T V; r LLVM operand; t type cell; c python constant"""
    __slots__ = 'k', 'r', 't', 'c'
    def __init__(s, k, r=None, t=None, c=None): s.k, s.r, s.t, s.c = k, r, t, c
def ci(x): return V('i', str(x), c=x)
VOID = V('V')

class Gen:
    def __init__(s, inf, opt):
        s.inf, s.o = inf, opt; s.glob = []; s.decl = {}; s.strs = {}; s.funs = []; s.md = []; s.tags = {}; s.heap = False; s.layouts = {}
        s.md += ['!0 = !{!"mote"}']; s.reach = {}; s.kern = []; s.tids = {}; s.types = [None, None]
    # ------------------------------------------------------------ program
    def run(s):
        todo = [s.inf.main]; s.reach = {}
        while todo:
            i = todo.pop()
            if id(i) in s.reach: continue
            s.reach[id(i)] = i; todo += i.calls.values()
        insts = list(s.reach.values()); s.gdir = set(); s.valuestructs(insts); s.mutations(insts); s.constants(insts); s.direct(insts); s.analyse(insts)
        for i in insts: s.function(i)
        if s.gcol: s.collectall()
        s.typetable()
        at = f'"target-cpu"="{s.o.cpu}" "target-features"="{s.o.feat}" "prefer-vector-width"="{s.o.vb*8}" "min-legal-vector-width"="{s.o.vb*8}"'
        s.glob += [f'@g.{n} = internal global {s.lt(F(s.inf.main.vars[n]))} {s.zero(F(s.inf.main.vars[n]))}' for n in sorted(s.inf.shared) if n in s.inf.main.vars]
        s.glob += [f'{q} = internal global i32 0' for q in sorted(s.gviews)]+['@nilhdr = internal constant [4 x i32] zeroinitializer, align 8']
        if s.o.win: at = 'noredzone '+at; s.md.append(f'!{len(s.md)} = !{{i64 0, i64 2147483648}}')              # the handler that provides memory runs on the same stack; H is a plain number, not relative to the code
        return '\n'.join([f'target triple = "{s.o.triple}"', '@H = external global [0 x i8]'+(f', !absolute_symbol !{len(s.md)-1}' if s.o.win else '')]+s.glob+s.funs+sorted(s.decl.values())+[f'attributes #0 = {{ nounwind {at} }}', f'attributes #1 = {{ nounwind minsize optsize {at} }}', 'attributes #2 = { cold noreturn nounwind }', f'attributes #3 = {{ nounwind {"noredzone " if s.o.win else ""}"target-cpu"="{s.o.cpu}" "target-features"="{s.o.feat}" "prefer-vector-width"="{min(s.o.vb*8, 256)}" }}']+s.md)+'\n'
    def valuestructs(s, insts):
        """small structs whose fields are never assigned, that are never nil and never compared, are values: they live inside lists,
        maps, other structs and registers instead of behind a reference"""
        bad = set(s.inf.nilable); s.vals = set(); FS = s.inf.fields; name = lambda i, e: (lambda c: c.n if c.k == 'R' else None)(F(i.ty.get(id(e))) if id(e) in i.ty else F((i if '.' in e.a[0] or i is s.inf.main or e.a[0] in i.f['locals'] else s.inf.main).vars.get(e.a[0])) if e.k == 'var' else F(None))
        for i in insts:
            for n in walk(i.f['body']):
                k, a = n.k, n.a; q = []
                if k in ('if', 'while', 'cond'): q = [a[0]]
                elif k == 'un': q = [a[1]]
                elif k == 'bin': q = [a[1], a[2]]
                elif k == 'nary': q = list(a[1])
                elif k == 'red' and a[0] in ('any', 'all', 'count'): q = [a[2]]
                elif k in ('set', 'aug'): q = [t.a[0] for t in (a[0] if k == 'set' else [a[0]]) if t.k == 'fld']
                elif k == 'call' and a[0] in FS and id(n) not in i.calls: bad |= {F(c).n for c in list(FS[a[0]].values())[len(a[1]):] if F(c).k == 'R'}
                bad |= {name(i, x) for x in q if isinstance(x, N)}
        def size(n, seen):
            """words of a struct stored by value; large when it contains itself"""
            if n in bad or n in seen: return 99 if n in seen else 1
            return sum(sz(c, seen | {n}) for c in FS[n].values())
        def sz(c, seen): c = F(c); return size(c.n, seen) if c.k == 'R' else sum(sz(x, seen) for x in c.a) if c.k == 'T' else 1
        while True:
            more = {n for n in FS if n not in bad and size(n, frozenset()) > 4}
            if not more: break
            bad |= more
        s.vals = {n for n in FS if n not in bad and FS[n]}
        if not s.vals: return
        seen = set(); todo = [c for i in insts for c in [*i.vars.values(), *i.ps, i.ret, *i.ty.values()]]+[c for f in FS.values() for c in f.values()]
        while todo:
            c = F(todo.pop())
            if id(c) in seen or c is None: continue
            seen.add(id(c)); todo += c.a
            if c.k == 'R' and c.n in s.vals: c.k = 'T'; c.a = list(FS[c.n].values()); todo += c.a
    def analyse(s, insts):
        """call graph facts: which functions allocate, which are hot, whether regions are used at all"""
        def ty(i, e): return F(i.ty.get(id(e)))
        for i in insts:
            i.alloc = False; i.loops = any(n.k in ('for', 'while', 'red', 'comp', 'redarr') for n in walk(i.f['body'])); i.hot = False
        ch = True
        while ch:
            ch = False
            for i in insts:
                if not i.alloc and s.allocs(i, i.f['body']): i.alloc = ch = True
        for i in insts: i.quiet = not any(n.k == 'expr' or n.k == 'call' and id(n) not in i.calls and n.a[0] in ('put', 'bytes', 'write', 'exit', 'read', 'run', 'env', 'has', 'drop', 'warn') for n in walk(i.f['body']))
        ch = True
        while ch:
            ch = False
            for i in insts:
                if i.quiet and not all(c.quiet for c in i.calls.values()): i.quiet = False; ch = True
        def reach(i, seen):
            for c in i.calls.values():
                if id(c) not in seen: seen[id(c)] = c; reach(c, seen)
            return seen
        for i in insts:
            if id(i) in reach(i, {}): i.hot = True
            for n in walk(i.f['body']):
                if n.k in ('for', 'while', 'red', 'comp'):
                    for q in walk(n):
                        if q.k == 'call' and id(q) in i.calls: i.calls[id(q)].hot = True
        ch = True
        while ch:
            ch = False
            for i in insts:
                if i.hot:
                    for c in i.calls.values():
                        if not c.hot: c.hot = ch = True
        s.hasreg = s.window = False; st = {n.a[0] for i in insts for n in walk(i.f['body']) if n.k == 'var' and n.a[0] in ('lines', 'words', 'ints', 'input', 'line') and not s.isvar(i, n.a[0])}; s.onlywords = st == {'words'}
        for i in insts:
            for n in walk(i.f['body']):
                if i is not s.inf.main and s.wantfreg(i): s.hasreg = True
                if n.k in ('for', 'while', 'red', 'comp') and s.wantregion(i, n):
                    s.hasreg = True
                    if n.k != 'while' and (n.a[1] if n.k == 'red' else n.a[0])[0].k == 'each': s.window |= s.stream(i, (n.a[1] if n.k == 'red' else n.a[0])[0].a[1])
    def allocs(s, i, x):
        skip = {id(n.a[1][0]) for n in walk(x) if n.k == 'set' and n.a[0][0].k == 'var' and s.vkey(i, n.a[0][0].a[0]) in s.dir}; skip |= {id(q.a[1]) for q in walk(x) if q.k == 'bin' and id(q) in skip}; skip |= {id(r) for q in walk(x) if q.k == 'mlit' and id(q) in skip for r in q.a[0]}
        skip |= {id(n.a[1]) for n in walk(x) if n.k == 'each' and n.a[1].k == 'lit' and 0 < len(n.a[1].a[0]) <= 32 and not s.o.small}
        skip |= {id(n.a[1][0]) for n in walk(x) if n.k == 'call' and n.a[0] == 'put' and n.a[1][0].k == 'call' and n.a[1][0].a[0] == 'chr'}
        for n in walk(x):
            if id(n) in skip: continue
            if n.k in ('lit', 'mlit', 'map', 'typed', 'comp', 'fmt'): return True
            if n.k == 'red' and n.a[0] == 'sort': return True
            if n.k == 'slice' and F(i.ty.get(id(n))).k == 'L': return True
            if n.k == 'bin' and n.a[0] in '+*' and F(i.ty.get(id(n))).k in ('S', 'L'): return True
            if n.k == 'aug' and F(i.ty.get(id(n.a[0]))).k == 'S': return True
            if n.k == 'var' and n.a[0] in ('lines', 'words', 'ints', 'input', 'line', 'args') and not s.isvar(i, n.a[0]): return True
            if n.k == 'call':
                if id(n) in i.calls:
                    if i.calls[id(n)].alloc: return True
                elif n.a[0] in s.inf.fields and n.a[0] not in s.vals or n.a[0] in ALLOC: return True
        return False
    def wantregion(s, i, n):
        if n.k == 'red': body = [n.a[1][1:], n.a[2]] if n.a[1][0].k == 'each' else [n.a[1], n.a[2]]; ok = n.a[0] != 'sort' and F(i.ty.get(id(n))).k in ('i', 'f') and n.a[1][0].k != 'if'
        elif n.k == 'comp': body = n.a[1]; ok = F(F(i.ty.get(id(n))).a[0]).k in ('i', 'f')
        elif n.k == 'for': body = [n.a[0][1:], n.a[1]]; ok = True
        else: body = [n.a[0], n.a[1]]; ok = True
        tok = n.k != 'while' and any(g.k == 'each' and g.a[1].k == 'var' and g.a[1].a[0] in ('lines', 'words') and not s.isvar(i, g.a[1].a[0]) for g in (n.a[1] if n.k == 'red' else n.a[0]))
        return ok and (tok or s.allocs(i, body))
    def wantfreg(s, i):
        """functions that keep references in local variables clean up after themselves"""
        return i.alloc and any(q.k == 'var' and s.hasref(i.vars.get(q.a[0])) and q.a[0] not in s.inf.shared for n in walk(i.f['body']) if n.k in ('set', 'aug') for t in (n.a[0] if n.k == 'set' else [n.a[0]]) for q in ([t] if t.k == 'var' else t.a[0] if t.k == 'tup' else []))
    def stream(s, i, x): return x.k == 'var' and x.a[0] in ('lines', 'words') and not s.isvar(i, x.a[0])
    def isvar(s, i, n): return '.' in n or n in i.f['locals'] or n in s.inf.gl

    # ------------------------------------------------------------ types and layout
    def lt(s, c):
        c = F(c)
        if c.k in ('i', 'S', None): return 'i64'
        if c.k == 'f': return 'double'
        if c.k == 'T': return '{ '+', '.join(s.lt(x) for x in c.a)+' }'
        if c.k == 'V': return 'void'
        return 'i32'
    def zero(s, c): c = F(c); return 'zeroinitializer' if c.k == 'T' else fl(0) if c.k == 'f' else '0'
    def st(s, c):
        """storage form inside lists and structs: (llvm type, bytes, extension)"""
        c = F(c)
        if c.k == 'i':
            if c.fix: return {'u8': ('i8', 1, 'zext'), 'u16': ('i16', 2, 'zext'), 'u32': ('i32', 4, 'zext'), 'i32': ('i32', 4, 'sext'), 'i64': ('i64', 8, None)}[c.fix]
            return ('i8', 1, 'zext') if c.b <= 8 else ('i16', 2, 'zext') if c.b <= 16 else ('i32', 4, 'zext') if c.b <= 32 else ('i64', 8, None)
        if c.k == 'f': return ('float', 4, 'fpext') if c.fix == 'f32' else ('double', 8, None)
        if c.k in ('S', None): return 'i64', 8, None
        if c.k == 'T':
            o = al = 0
            for x in c.a: z = 4 if s.lt(x) == 'i32' else s.st(x)[1] if F(x).k == 'T' else 8; q = 4 if z == 4 else 8; al = max(al, q); o = (o+q-1)//q*q+z
            return s.lt(c), (o+al-1)//al*al, None
        return 'i32', 4, None
    def layout(s, n):
        """struct fields sorted by size: {field: offset}, size"""
        if n not in s.layouts:
            f = s.inf.fields[n]; o, d = 0, {}
            for k in sorted(f, key=lambda k: -min(8, s.st(f[k])[1])): d[k] = o; o += s.st(f[k])[1]
            s.layouts[n] = d, max(8, (o+7)//8*8)
        return s.layouts[n]
    def tid(s, c):
        """number of a type in the collector's table (0 = no references)"""
        c = F(c)
        if c.k == 'S': return 1
        if c.k not in REF: return 0
        def key(c, n=0):
            c = F(c); return c.n if c.k == 'R' else (c.k or '?')+(str(s.st(c)[1]) if c.k in ('i', 'f') else '')+('('+','.join(key(x, n+1) for x in c.a)+')' if c.a and n < 9 else '')
        k = key(c)
        if k in s.tids: return s.tids[k]
        s.tids[k] = n = len(s.types); s.types.append(None)
        if c.k == 'R':
            d, z = s.layout(c.n); ps = []
            for f, x in s.inf.fields[c.n].items(): ps += s.ptrs(x, d[f])
            s.types[n] = [2, z, ps]
        elif c.k == 'M':
            ps = []; o = 8*s.koff(c.a[0])
            for x in c.a: q, o = s.wptrs(x, o); ps += q
            s.types[n] = [4, o, ps]
        else: s.types[n] = [5 if c.k == 'X' else 3, s.st(c.a[0])[1], s.ptrs(c.a[0], 0)]
        return n
    def ptrs(s, c, o):
        c = F(c)
        if c.k == 'T':
            r = []
            for x in c.a:
                z = s.st(x)[1] if F(x).k == 'T' else 4 if s.lt(x) == 'i32' else 8; al = 4 if z == 4 else 8; o = (o+al-1)//al*al; r += s.ptrs(x, o); o += z
            return r
        t = s.tid(c); return [(o, t)] if t else []
    def wptrs(s, c, o):
        c = F(c)
        if c.k == 'T':
            r = []
            for x in c.a: q, o = s.wptrs(x, o); r += q
            return r, o
        t = s.tid(c); return ([(o, t)] if t else []), o+8
    def typetable(s):
        w, ix = [0, 0, 0], [0, 0]
        for t in s.types[2:]: ix.append(len(w)); w += [t[0], t[1], len(t[2])]+[y for p in t[2] for y in p]
        s.glob += [f'@rt_types = constant [{len(w)} x i32] ['+', '.join(f'i32 {x}' for x in w)+']', f'@rt_typeix = constant [{len(ix)} x i32] ['+', '.join(f'i32 {x}' for x in ix)+']']
    def tag(s, name):
        if name not in s.tags:
            n = len(s.md); s.md += [f'!{n} = !{{!"{name}", !0, i64 0}}', f'!{n+1} = !{{!{n}, !{n}, i64 0}}']; s.tags[name] = f', !tbaa !{n+1}'
        return s.tags[name]
    def etag(s, c): c = F(c); return s.tag('ref' if c.k in REF+('N',) else 'str' if c.k == 'S' else 'tup' if c.k == 'T' else s.st(c)[0])

    # ------------------------------------------------------------ emission helpers
    def e(s, x): s.out.append('  '+x)
    def op(s, x): s.t += 1; r = f'%t{s.t}'; s.out.append(f'  {r} = {x}'); return r
    def lab(s): s.t += 1; return f'L{s.t}'
    def lbl(s, l): s.out.append(l+':'); s.blk = l
    def jmp(s, l, md=''): s.e(f'br label %{l}{md}'); 
    def br(s, c, a, b, md=''): s.e(f'br i1 {c}, label %{a}, label %{b}{md}')
    def dead(s): s.lbl(s.lab())
    def slot(s, ty, name=None):
        s.t += 1; n = name or f'%x{s.t}'
        if n not in s.alloca: s.alloca[n] = ty
        return n
    def call(s, ret, name, *args, cc=''):
        rt = s.o.pair if name == 'rt_mocc' else ''
        if name not in s.decl and not cc: s.decl[name] = f'declare {rt}{ret} @{name}({", ".join(s.aty(a) for a in args)})'+(' #2' if name == 'rt_trap' else '')
        x = f'call {cc or rt}{ret} @{name}({", ".join(args)})'
        if name.startswith('rt_'): s.heap = True
        if ret == 'void': return s.e(x)
        r = s.op(x)
        if name in ('rt_list', 'rt_rep', 'rt_zeros', 'rt_sub', 'rt_cat2', 'rt_matrix', 'rt_map', 'rt_split', 'rt_tokens', 'rt_ints', 'rt_mcopy'): s.alive.add(r)
        return r
    alive = frozenset()
    @staticmethod
    def aty(a): return a[:a.rindex('}')+1] if a[0] == '{' else a[:a.index('>')+1] if a[0] == '<' else a.split(' ')[0]
    def trap(s, e, kind):
        """shared cold block per line and reason"""
        k = (e.ln, kind)
        if k not in s.traps: s.traps[k] = f'trap{len(s.traps)}'
        return s.traps[k]
    def guard(s, ok, e, kind):
        if ok == 'true': return
        l = s.lab(); s.e(f'br i1 {ok}, label %{l}, label %{s.trap(e, kind)}, !prof !{s.likely()}'); s.lbl(l)
    def likely(s):
        if 'likely' not in s.tags: s.tags['likely'] = len(s.md); s.md.append(f'!{len(s.md)} = !{{!"branch_weights", i32 1048576, i32 1}}')
        return s.tags['likely']
    def addr(s, h, off=0): a = s.op(f'shl nuw nsw i64 {s.op(f"zext i32 {h} to i64")}, 3'); p = s.op(f'getelementptr i8, ptr @H, i64 {a}'); return s.op(f'getelementptr i8, ptr {p}, i64 {off}') if off else p
    # Views: a list whose alias class (type cell) never changes its length keeps address, length and width as plain values next to every
    # variable holding it.  They are read together with the variable, written with it, and refreshed when a collection moved the object.
    def stable(s, c, p=None): c = F(c); return not s.o.small and (c.k == 'X' or c.k == 'L' and id(c) not in s.mut) and not (p and s.priv and (id(s.i), p[3:] if p[:3] == '%v.' else p) in s.priv)
    def fields(s, c): return (0, 1, 3) if F(c).k == 'X' else (0, 1)
    def look(s, r, c):
        """header fields of a list value; nil reads as an empty list"""
        if r in s.viewof: return s.viewof[r]
        b = s.addr(r) if r in s.alive else s.op(f'select i1 {s.op(f"icmp eq i32 {r}, 0")}, ptr @nilhdr, ptr {s.addr(r)}')
        return {f: s.op(f'load i32, ptr {s.op(f"getelementptr i8, ptr {b}, i64 {4*f}") if f else b}, align 4{s.tag("hdr")}') for f in s.fields(c)}
    def vslot(s, p, f):
        q = f'{p}.v{f}'
        if p[0] == '@': s.gviews.add(q); return q
        return s.slot('i32', q)
    def keepview(s, p, r, c):
        if s.stable(c, p):
            for f, x in s.look(r, c).items(): s.e(f'store i32 {x}, ptr {s.vslot(p, f)}{s.tag("global") if p[0] == "@" else ""}')
    def mutations(s, insts):
        """alias classes of lists that anything in the program lengthens or shortens"""
        s.mut = set(); s.gviews = set(); s.viewof = {}; s.priv = set()
        def note(i, q):
            c = i.ty.get(id(q)) or (i if '.' in q.a[0] or i is s.inf.main or q.a[0] in i.f['locals'] else s.inf.main).vars.get(q.a[0]) if q.k == 'var' else i.ty.get(id(q))
            if q.k == 'var' and q.a[0] in private: s.priv.add((id(i), q.a[0])); return
            if c is not None: s.mut.add(id(F(c)))
        for i in insts:
            private = s.privates(i)
            for n in walk(i.f['body']):
                if n.k == 'aug': note(i, n.a[0])
                elif n.k == 'call' and id(n) not in i.calls and n.a[0] in ('push', 'pop', 'insert', 'resize', 'clear'): note(i, n.a[1][0])
                elif n.k == 'comp' and n.rec: note(i, n)
    def privates(s, i):
        """local variables that only ever hold lists created right there, and whose last change comes before the list is handed on:
        changing such a list cannot change the list of any other variable"""
        ok, bad = set(), set(i.f['ps']) | {n for n in s.inf.shared if '.' not in n}; new = ('lit', 'comp', 'typed', 'slice', 'mlit'); mut, esc, clock = {}, {}, [0]
        def fresh(e): return e.k in new or e.k == 'bin' and e.a[0] in ('+', '*') and F(i.ty.get(id(e))).k == 'L' or e.k == 'call' and id(e) not in i.calls and e.a[0] in ('copy', 'split', 'keys', 'vals', 'rev')
        def event(d, v, loops): clock[0] += 1; d.setdefault(v, []).append((clock[0], loops))
        def see(e, free, L):
            """free: the occurrence of a variable in this place does not create another reference.  L: enclosing loops, outermost first"""
            if isinstance(e, (list, tuple)):
                for x in e: see(x, free, L)
                return
            if not isinstance(e, N): return
            k, a = e.k, e.a
            if k == 'var':
                if not free: event(esc, a[0], L)
            elif k == 'set':
                see(a[1], False, L)
                for t in a[0]:
                    if t.k == 'var':
                        if len(a[0]) == len(a[1]) and fresh(a[1][a[0].index(t)]): ok.add(t.a[0])
                        else: bad.add(t.a[0])
                    elif t.k == 'tup': bad.update(q.a[0] for q in t.a[0] if q.k == 'var'); see([q for q in t.a[0] if q.k != 'var'], False, L)
                    else: see(t, False, L)
            elif k == 'aug':
                see(a[2], a[1] == 'extend', L); see(a[0], True, L)
                if a[0].k == 'var': event(mut, a[0].a[0], L)
            elif k == 'idx': see(a[0], True, L); see(a[1], False, L)
            elif k in ('slice', 'dim'): see(a[0], True, L); see(a[1:], False, L)
            elif k == 'each': bad.update(a[0]); see(a[1], True, L)
            elif k == 'rng': bad.add(a[0]); see(a[1:], False, L)
            elif k == 'redarr': see(a[1], True, L)
            elif k == 'return': see(a[0], a[0] is not None and a[0].k == 'var', L)
            elif k in ('for', 'while', 'comp', 'red'): see(a, False, L+(e,))
            elif k == 'call' and id(e) not in i.calls and a[0] in ('len', 'push', 'pop', 'insert', 'resize', 'clear', 'swap', 'join', 'copy', 'rev', 'sort', 'bytes') and a[1]:
                see(a[1][1:], False, L); see(a[1][0], True, L)
                if a[1][0].k == 'var' and a[0] in ('push', 'pop', 'insert', 'resize', 'clear'): event(mut, a[1][0].a[0], L)
            else: see(a, False, L)
        see(i.f['body'], False, ())
        def late(v):
            """may a change follow a hand-over?"""
            for t1, l1 in mut.get(v, ()):
                for t2, l2 in esc.get(v, ()):
                    if t2 < t1: return True
                    both = [x for x in l1 if any(x is y for y in l2)]                # in a common loop the hand-over of one round precedes the change of the next, unless the list is new in every round
                    if both and not (both[-1].k == 'for' and s.born(v, both[-1].a[1])): return True
            return False
        return {v for v in ok-bad if not late(v)}
    def hdr(s, h, f):
        v = s.viewof.get(h)
        if v and f in v: return v[f]
        return s.op(f'load i32, ptr {s.addr(h, 4*f)}, align 4{s.tag("hdr")}')
    def hlen(s, h): return s.op(f'zext i32 {s.hdr(h, 1)} to i64')
    def loadp(s, p, c):
        """load an element of type c from address p"""
        c = F(c); t, z, x = s.st(c); r = s.op(f'load {t}, ptr {p}, align {min(z, 8) if c.k != "T" else 4 if s.st(c)[1] % 8 else 8}{s.etag(c)}')
        if x: r = s.op(f'{x} {t} {r} to {s.lt(c)}')
        return s.val(r, c)
    def storep(s, p, v, c):
        c = F(c); t, z, x = s.st(c); r = s.conv(v, c)
        if x: r = s.op(f'{"fptrunc" if c.k == "f" else "trunc"} {s.lt(c)} {r} to {t}')
        s.e(f'store {t} {r}, ptr {p}, align {min(z, 8) if c.k != "T" else 4 if s.st(c)[1] % 8 else 8}{s.etag(c)}')
    def val(s, r, c): c = F(c); return V({'i': 'i', None: 'i', 'f': 'f', 'S': 'S', 'T': 'T', 'V': 'V'}.get(c.k, 'h'), r, c)
    def conv(s, v, c):
        """operand of value v in the representation of type c"""
        c = F(c)
        if v.k == 'V': return s.zero(c)
        if c.k == 'f':
            if v.k == 'f': return v.r
            if v.c is not None: return fl(v.c)
            return s.op(f'sitofp i64 {s.i64(v)} to double')
        if c.k in ('i', None): return s.i64(v) if v.k in 'ib' else v.r if v.k in 'S' else s.op(f'zext i32 {v.r} to i64') if v.k == 'h' else s.op(f'fptosi double {v.r} to i64') if v.k == 'f' else v.r
        if c.k == 'T':
            if s.lt(c) == s.lt(v.t): return v.r
            r = 'undef'
            for j, x in enumerate(c.a): q = s.val(s.op(f'extractvalue {s.lt(v.t)} {v.r}, {j}'), F(v.t).a[j]); r = s.op(f'insertvalue {s.lt(c)} {r}, {s.lt(x)} {s.conv(q, x)}, {j}')
            return r
        return v.r
    def i64(s, v):
        if v.k == 'b': return str(int(v.c)) if v.c is not None else s.op(f'zext i1 {v.r} to i64')
        if v.k == 'f': return s.op(f'fptosi double {v.r} to i64')
        return v.r
    def b1(s, v):
        """truth value"""
        if v.c is not None: return 'true' if v.c else 'false'
        if v.k == 'b': return v.r
        if v.k == 'i': return s.op(f'icmp ne i64 {v.r}, 0')
        if v.k == 'f': return s.op(f'fcmp une double {v.r}, {fl(0)}')
        if v.k == 'S': return s.op(f'icmp ugt i64 {v.r}, 34359738367')
        if v.k == 'h' and F(v.t).k in ('L', 'X', 'M'): return s.op(f'icmp ne i32 {s.hdr(v.r, 1)}, 0')
        if v.k == 'h': return s.op(f'icmp ne i32 {v.r}, 0')
        raise Err('no truth value')
    def nat(s, e): c = s.ty(e); return c.k == 'i' and c.b < 63

    # ------------------------------------------------------------ functions
    def function(s, i):
        s.i = i; s.t = 0; s.viewof = {}; s.alive = set(); s.out = []; s.alloca = {}; s.traps = {}; s.loops = []; s.bind = {}; s.regs = []; s.safe = set(); s.blk = 'entry'; s.ismain = i is s.inf.main
        body = i.f['body']; s.names = {}
        for n in walk(body):
            if n.k == 'var': s.names[n.a[0]] = s.names.get(n.a[0], 0)+1
        ps = []
        for j, (p, c) in enumerate(zip(i.f['ps'], i.ps)):
            vc = i.vars.get(p, c); s.names[p] = s.names.get(p, 0)+1
            ps.append(f'{s.lt(c)} %a{j}'); r = s.conv(s.val(f"%a{j}", c), vc); s.e(f'store {s.lt(vc)} {r}, ptr {s.varp(p)}'); s.keepview(s.varp(p), r, vc)
        s.freg = None
        if not s.ismain and s.wantfreg(i): h = [None, None, None]; s.open(h, True); s.freg = h[2]
        s.block(body); ret = 'void' if s.ismain else s.lt(i.ret); ret = 'void' if F(i.ret).k in ('V', None) else ret
        if s.freg: s.finish(None)
        s.e('ret void' if ret == 'void' else f'ret {ret} {s.zero(i.ret)}')
        for (ln, kind), l in s.traps.items(): s.lbl(l); s.call('void', 'rt_trap', f'i64 {ln << 4 | kind}'); s.e('unreachable')
        al = [f'  {k} = alloca {t}, align {16 if t[0] == "[" else 8}' for k, t in s.alloca.items()]
        zi = [f'  store {t} {"0" if t[0] == "i" else fl(0) if t == "double" else "zeroinitializer"}, ptr {k}' for k, t in s.alloca.items() if k.startswith('%v.')]
        sig = f'define void @mote_main() {"#1" if s.o.small else "#3"} {{' if s.ismain else f'define internal {s.o.cc} {ret} @f.{i.name}({", ".join(ps)}) {"#3" if (i.hot or i.loops) and not s.o.small else "#1"} {{'
        text = '\n'.join([sig, 'start:']+al+zi+['  br label %entry', 'entry:']+s.clean(s.out)+['}']); s.funs += [text] if s.ismain else s.unfold(i, text)
    def unfold(s, i, text):
        """a small recursive function is inlined into itself a few times: fewer calls, and conditions known from the outer level fall away"""
        me = f'@f.{i.name}('; cc = 'call '+s.o.cc; c = text.count(cc)-sum(1 for l in text.split('\n') if cc in l and me not in l); n = text.count('\n')
        if s.o.small or not c or s.freg or i.loops or not i.hot: return [text]
        lv, total = 0, n
        while lv < 3 and total+n*c**(lv+1) <= 1200: lv += 1; total += n*c**lv
        if not lv: return [text]
        head, body = text.split('\n', 1); nm = lambda k: f'@f.{i.name}.in{k}(' if k else me; out = []
        for k in range(lv+1): out.append((head if not k else re.sub(r' #\d+ \{$', ' alwaysinline #0 {', head.replace(me, nm(k))))+'\n'+body.replace(me, nm((k+1) % (lv+1))))
        return out
    @staticmethod
    def clean(out):
        """drop instructions after a terminator"""
        r, dead = [], False
        for l in out:
            if l[0] != ' ': dead = False
            if not dead: r.append(l)
            if l.startswith(('  br ', '  ret ', '  unreachable')): dead = True
        return r
    def vcell(s, n): return F((s.i if s.islocal(n) else s.inf.main).vars[n])
    def islocal(s, n): return '.' in n or s.i is s.inf.main or n in s.i.f['locals']
    def varp(s, n):
        if n in s.inf.shared and '.' not in n and (s.ismain or n not in s.i.f['locals']): return f'@g.{n}'
        return s.slot(s.lt(s.vcell(n)), f'%v.{n}')
    def ty(s, e): return F(s.i.ty.get(id(e)))

    # ------------------------------------------------------------ constants, and arrays whose shape is known at compile time
    def constants(s, insts):
        """variables that are assigned one constant, once"""
        s.const = {}; s.setcount = {}; s.cstr = {}
        for i in insts:
            for n in walk(i.f['body']):
                if n.k in ('set', 'aug', 'for', 'red', 'comp'):
                    ts = n.a[0] if n.k == 'set' else [n.a[0]] if n.k == 'aug' else []
                    for t in ts:
                        for q in ([t] if t.k == 'var' else t.a[0] if t.k == 'tup' else []):
                            if q.k == 'var': k = s.vkey(i, q.a[0]); s.setcount[k] = s.setcount.get(k, 0)+(2 if n.k == 'aug' else 1)
        for i in insts:
            for p in i.f['ps']: k = s.vkey(i, p); s.setcount[k] = s.setcount.get(k, 0)+2
        for _ in range(3):
            for i in insts:
                for st in i.f['body']:
                    if st.k == 'set' and len(st.a[0]) == len(st.a[1]):
                        for t, v in zip(*st.a):
                            if t.k == 'var' and s.setcount.get(s.vkey(i, t.a[0])) == 1:
                                c = s.ceval(i, v)
                                if v.k == 'str': s.cstr[s.vkey(i, t.a[0])] = v.a[0]
                                if c is not None: s.const[s.vkey(i, t.a[0])] = c
    def vkey(s, i, n): return (i.name if '.' in n or i is s.inf.main or n in i.f['locals'] else 'main', n)
    def ceval(s, i, e):
        """integer value of a constant expression, or None"""
        if e.k == 'num': return e.a[0] if isinstance(e.a[0], int) else None
        if e.k == 'var': return s.const.get(s.vkey(i, e.a[0]))
        if e.k == 'un' and e.a[0] == '-': c = s.ceval(i, e.a[1]); return None if c is None else -c
        if e.k == 'bin' and e.a[0] in ('+', '-', '*', '//', '**', '<<', '%'):
            x, y = s.ceval(i, e.a[1]), s.ceval(i, e.a[2])
            if x is None or y is None or e.a[0] in ('//', '%') and y == 0 or e.a[0] in ('**', '<<') and not 0 <= y < 63: return None
            r = {'+': x+y, '-': x-y, '*': x*y}.get(e.a[0]); r = r if r is not None else x//y if e.a[0] == '//' else x % y if e.a[0] == '%' else x**y if e.a[0] == '**' else x << y
            return r if abs(r) < 1 << 62 else None
        return None
    def shape(s, i, x):
        """constant extents of a new list or matrix, or None"""
        def rng(g):
            if g.k != 'rng' or g.a[3] is not None: return None
            lo, hi = s.ceval(i, g.a[1]), s.ceval(i, g.a[2])
            if hi is None and g.a[2].k == 'dim' and g.a[2].a[0].k == 'var': hi = (s.shp.get(s.vkey(i, g.a[2].a[0].a[0]), (None, None))+(None,))[g.a[2].a[1]]
            return None if lo is None or hi is None else max(0, hi-lo+bool(g.a[4]))
        if x.k == 'lit': r = (len(x.a[0]),)
        elif x.k == 'mlit': r = (len(x.a[0]), len(x.a[0][0].a[0]))
        elif x.k == 'comp': r = tuple(rng(g) for g in x.a[0]) if len(x.a[0]) == (2 if F(i.ty.get(id(x))).k == 'X' else 1) else (None,)
        elif x.k == 'typed': r = (s.ceval(i, x.a[1]),)
        elif x.k == 'bin' and x.a[0] == '*' and x.a[1].k == 'lit' and len(x.a[1].a[0]) == 1: r = (s.ceval(i, x.a[2]),)
        else: return None
        n = 1
        for q in r: n *= q or 0
        return r if n and 0 < n <= 1 << 28 else None
    def direct(s, insts):
        """variables holding number arrays of one constant shape that are only indexed, iterated and measured: no header, no heap"""
        s.lastv = {}; s.dir = {}; s.shp = {}; total = 0                     # shp: assumed shapes, confirmed when every assignment agrees
        for again in range(3):
            ok, bad, good, sites = {}, set(), set(), {}
            for i in insts:
                for n in walk(i.f['body']):
                    if n.k == 'set' and len(n.a[0]) == len(n.a[1]) == 1 and n.a[0][0].k == 'var' and not n.a[1][0].rec:
                        t = n.a[0][0]; k = s.vkey(i, t.a[0]); c = F((i if k[0] == i.name else s.inf.main).vars.get(t.a[0]))
                        z = s.shape(i, n.a[1][0]) if c.k in ('L', 'X') and F(c.a[0]).k in ('i', 'f') and t.a[0] not in (i.f['ps'] if k[0] == i.name else ()) else None
                        if z: s.shp.setdefault(k, z)
                        if z and ok.get(k, (z,))[0] == z: ok[k] = (z, F(c.a[0])); good.add(id(t)); sites.setdefault(k, []).append((i, n))
                        else: bad.add(k)
                    if n.k == 'idx' and n.a[0].k == 'var' or n.k == 'dim' and n.a[0].k == 'var': good.add(id(n.a[0]))
                    if n.k == 'call' and n.a[0] in ('len', 'swap') and n.a[1][0].k == 'var' and id(n) not in i.calls: good.add(id(n.a[1][0]))
                    if n.k in ('each', 'redarr') and n.a[1].k == 'var' and not (n.k == 'redarr' and n.a[0].startswith('arg')): good.add(id(n.a[1]))
            for i in insts:
                for n in walk(i.f['body']):
                    if n.k == 'var' and s.vkey(i, n.a[0]) in ok and id(n) not in good: bad.add(s.vkey(i, n.a[0]))
            for k, (z, ec) in ok.items():
                if k in bad: s.dir.pop(k, None); continue
                n = s.st(ec)[1]
                for q in z: n *= q
                rec = next((i for i in insts if i.name == k[0]), None); small = n <= 1024 and not (k[1] in s.inf.shared and '.' not in k[1])
                if not small and (k[0] != 'main' or n > 1 << 30): s.dir.pop(k, None); continue                    # large arrays of functions stay on the heap (recursion)
                s.dir[k] = (z, ec, small, any(s.refs(k[1], st.a[1]) for _, st in sites[k]) and len(sites[k]) > 1)
        big = [k for k, d in s.dir.items() if not d[2]]
        for k in big:
            z, ec, _, two = s.dir[k]; n = 1
            for q in z: n *= q
            total += n*s.st(ec)[1]*(1+two)
            if total > 1 << 30: del s.dir[k]
    def dirptr(s, k):
        z, ec, small, two = s.dir[k]; n = 1; t = s.st(ec)[0]
        for q in z: n *= q
        if small: return s.slot(f'[{n} x {t}]', f'%l.{k[1]}')
        g = f'@d.{k[1]}'
        if g not in s.gdir:
            s.gdir.add(g); s.glob.append(f'{g} = internal global [{n} x {t}] zeroinitializer, align 64')
            if two: s.glob += [f'{g}.b = internal global [{n} x {t}] zeroinitializer, align 64', f'{g}.p = internal global ptr {g}', f'{g}.q = internal global ptr {g}.b']
        return s.op(f'load ptr, ptr {g}.p{s.tag("global")}') if two else g
    def isdir(s, x): return x.k == 'var' and s.vkey(s.i, x.a[0]) in s.dir
    def dirat(s, k, i, p=None): return s.op(f'getelementptr {s.st(s.dir[k][1])[0]}, ptr {p or s.dirptr(k)}, i64 {i}')
    def dirfill(s, v, x):
        k = s.vkey(s.i, v); z, ec, small, two = s.dir[k]; n = 1; t = s.st(ec)[0]; p = s.dirptr(k); g = f'@d.{v}'; self = s.refs(v, x) and not s.recur(v, x)
        for q in z: n *= q
        if not small and n*s.st(ec)[1] >= 1 << 21: s.call('void', 'rt_hugeat', f'ptr {p}', f'i64 {n*s.st(ec)[1]}')
        if two: p = s.op(f'load ptr, ptr {g}.q{s.tag("global")}')
        elif self and small: p = s.slot(f'[{n} x {t}]')
        if x.k in ('lit', 'mlit'):
            vs = [s.ex(y) for y in x.a[0]] if x.k == 'lit' else [s.ex(y) for r in x.a[0] for y in r.a[0]]
            for j, q in enumerate(vs): s.storep(s.dirat(k, j, p), q, ec)
        elif x.k == 'comp':
            s.unbind(x.a[1]); ix = []
            s.dirdims = z
            if not s.kernel(x, None, p): r = s.enter(x, [N('expr', [x.a[1]])]); s.gens(x.a[0], lambda nx: s.storep(s.dirat(k, ix[0] if len(z) == 1 else s.op(f'add nsw i64 {s.op(f"mul nsw i64 {ix[0]}, {z[1]}")}, {ix[1]}'), p), s.bodyx(x.a[1]), ec), x.a[1], r, ix); s.leave(r)
        else:
            q = s.ex(x.a[1].a[0][0]) if x.k == 'bin' else ci(0); s.forrange('0', str(n), '1', lambda i, nx: s.storep(s.dirat(k, i, p), q, ec))
        if two: o = s.op(f'load ptr, ptr {g}.p{s.tag("global")}'); s.e(f'store ptr {p}, ptr {g}.p{s.tag("global")}'); s.e(f'store ptr {o}, ptr {g}.q{s.tag("global")}')
        elif self and small: s.forrange('0', str(n), '1', lambda i, nx: s.storep(s.dirat(k, i), s.loadp(s.dirat(k, i, p), ec), ec))
    def recur(s, v, x): return False

    # ------------------------------------------------------------ regions
    def refs(s, n, x): return any(q.k == 'var' and q.a[0] == n for q in walk(x))
    def born(s, n, b):
        """does this block always assign n before reading it?"""
        ix = [i for i, st in enumerate(b) if s.refs(n, st)]
        if not ix: return True
        st = b[ix[0]]
        if st.k == 'set' and not s.refs(n, st.a[1]) and any(t.k == 'var' and t.a[0] == n or t.k == 'tup' and any(y.k == 'var' and y.a[0] == n for y in t.a[0]) for t in st.a[0]): return True
        if len(ix) > 1: return False
        if st.k == 'if': return not s.refs(n, st.a[0]) and s.born(n, st.a[1]) and s.born(n, st.a[2])
        if st.k in ('for', 'while'):
            if st.k == 'for' and any(n == g.a[0] if g.k == 'rng' else n in g.a[0] for g in st.a[0] if g.k in ('rng', 'each')): return True
            return not s.refs(n, st.a[0]) and s.born(n, st.a[1])
        return False
    def local_to(s, n, body):
        """is variable n born in every iteration of this loop body and unused elsewhere?  body None: the whole function"""
        if n in s.inf.shared and '.' not in n: return False
        if body is None: return True
        k = sum(1 for q in walk(body) if q.k == 'var' and q.a[0] == n)
        return k >= s.names.get(n, 0) and s.born(n, body)
    def enter(s, node, body):
        """region of a loop: opened by gens() once the first generator's operands are evaluated"""
        return [node, body, None] if s.wantregion(s.i, node) else None
    def open(s, h, now=False):
        """The outermost loop of ordinary code gets its region at once.  Everywhere else the region is opened only after an iteration
        really allocated something: loops that rarely allocate cost one comparison, and the first iteration's garbage falls to the enclosing region"""
        if now: return s.openfunction(h)
        lazy = bool(s.regs) or s.i.hot; m = s.slot('[12 x i64]'); mk = s.slot('i64'); s.gl_rt('rt_rm'); op = h0 = None
        if lazy: s.gl_rt('hp'); op, h0 = s.slot('i1'), s.slot('i64'); s.e(f'store i1 false, ptr {op}'); s.e(f'store i64 0, ptr {mk}'); s.e(f'store i64 {s.op("load i64, ptr @hp")}, ptr {h0}')
        r = (m, mk, h[1], op, h0); s.regs.append(r); h[2] = r
        if not lazy: s.doenter(r)
    def openfunction(s, h):
        """region of a whole function call: only once the surrounding region holds a fair amount of memory, so that small functions stay cheap"""
        m = s.slot('[12 x i64]'); mk = s.slot('i64'); op = s.slot('i1'); s.gl_rt('rt_rm'); s.gl_rt('hp'); s.gl_rt('rt_fr'); s.e(f'store i1 false, ptr {op}'); s.e(f'store i64 0, ptr {mk}')
        r = (m, mk, h[1], op, None); s.regs.append(r); h[2] = r; A, B = s.lab(), s.lab(); u = s.op(f'sub i64 {s.op("load i64, ptr @hp")}, {s.op("load i64, ptr @rt_rm")}')
        s.br(s.op(f'icmp uge i64 {u}, {s.op("load i64, ptr @rt_fr")}'), A, B); s.lbl(A); s.doenter(r); s.jmp(B); s.lbl(B)
    def around(s, r): return [q for q in s.regs[:s.regs.index(r)] if q[3]] if r in s.regs else []
    def doenter(s, r):
        """variables that outlive an enclosing region which is not open yet are pinned against this one"""
        s.call('void', 'rt_enter', f'ptr {r[0]}'); rm = s.op('load i64, ptr @rt_rm'); s.e(f'store i64 {rm}, ptr {r[1]}')
        if r[3]: s.e(f'store i1 true, ptr {r[3]}')
        for q in s.around(r): s.e(f'store i64 {s.op(f"select i1 {s.op(f"load i1, ptr {q[3]}")}, i64 {s.op(f"load i64, ptr {q[1]}")}, i64 {rm}")}, ptr {q[1]}')
    def roots(s, body):
        """variables that may still refer to memory of the iteration"""
        r = sorted(n for n in s.assigned_in(body) if s.islocal(n) and not (n in s.inf.shared and '.' not in n) and s.hasref(s.vcell(n)) and not s.local_to(n, body)) if body is not None else []
        return [s.varp(n) for n in r if n in s.i.vars], [s.vcell(n) for n in r]
    def hasref(s, c): c = F(c); return c.k in REF+('S',) or c.k == 'T' and any(s.hasref(x) for x in c.a)
    def collect(s, body, ret=None):
        """evacuate the survivors of a region"""
        s.call('void', 'rt_cbegin'); ps, cs = s.roots(body); gs = [n for n in sorted(s.inf.shared) if s.hasref(s.inf.main.vars.get(n))]; many = len(gs) > 4
        if not many: ps += [f'@g.{n}' for n in gs]; cs += [F(s.inf.main.vars[n]) for n in gs]
        for p, c in zip(ps, cs): s.e(f'store {s.lt(c)} {s.move(s.op(f"load {s.lt(c)}, ptr {p}"), c)}, ptr {p}')
        r = s.move(ret.r, ret.t) if ret is not None else None
        if many: s.gcol = gs; s.e(f'call {s.o.cc} void @gl.collect()')
        else: s.call('void', 'rt_cend')
        for p, c in zip(ps, cs):
            if s.stable(c, p): s.keepview(p, s.op(f'load i32, ptr {p}'), c)
        return r
    gcol = ()
    def collectall(s):
        """with many global variables their part of every collection, and its end, is one function"""
        s.i = s.inf.main; s.t = 0; s.viewof = {}; s.alive = set(); s.out = []; vs = [(f'@g.{n}', F(s.inf.main.vars[n])) for n in s.gcol]
        for p, c in vs: s.e(f'store {s.lt(c)} {s.move(s.op(f"load {s.lt(c)}, ptr {p}"), c)}, ptr {p}')
        s.call('void', 'rt_cend')
        for p, c in vs:
            if s.stable(c, p): s.keepview(p, s.op(f'load i32, ptr {p}'), c)
        s.funs.append('\n'.join([f'define internal {s.o.cc} void @gl.collect() noinline #1 {{']+s.out+['  ret void', '}']))
    def move(s, r, c):
        c = F(c)
        if c.k == 'T':
            for j, x in enumerate(c.a):
                if s.hasref(x): r = s.op(f'insertvalue {s.lt(c)} {r}, {s.lt(x)} {s.move(s.op(f"extractvalue {s.lt(c)} {r}, {j}"), x)}, {j}')
            return r
        if c.k == 'S': return s.call('i64', 'rt_croot', f'i64 {r}', 'i32 1')
        return s.op(f'trunc i64 {s.call("i64", "rt_croot", f"i64 {s.op(f"zext i32 {r} to i64")}", f"i32 {s.tid(c)}")} to i32') if c.k in REF else r
    def gl_rt(s, n): s.decl['@'+n] = f'@{n} = external global i64'
    def leave(s, r, pop=True):
        if r is None: return
        if isinstance(r, list): r = r[2]
        if r[3]: A, B = s.lab(), s.lab(); s.br(s.op(f'load i1, ptr {r[3]}'), A, B); s.lbl(A)
        s.call('void', 'rt_leave', f'ptr {r[0]}')
        for q in s.around(r): s.e(f'store i64 {s.op(f"select i1 {s.op(f"load i1, ptr {q[3]}")}, i64 {s.op(f"load i64, ptr {q[1]}")}, i64 0")}, ptr {q[1]}')
        if r[3]: s.jmp(B); s.lbl(B)
        if pop: s.regs.remove(r)
    def reset(s, r):
        """end of an iteration"""
        if not r: return
        r = r[2] if isinstance(r, list) else r; A, B = s.lab(), s.lab()
        if r[3]:
            L, O, X = s.lab(), s.lab(), s.lab(); s.br(s.op(f'load i1, ptr {r[3]}'), X, L); s.lbl(L); s.e(f'br i1 {s.op(f"icmp eq i64 {s.op("load i64, ptr @hp")}, {s.op(f"load i64, ptr {r[4]}")}")}, label %{B}, label %{O}'); s.lbl(O); s.doenter(r); s.jmp(B); s.lbl(X)
        s.e(f'br i1 {s.call("i1", "rt_iter")}, label %{A}, label %{B}, !prof !{s.unlikely()}'); s.lbl(A); s.collect(r[2]); s.jmp(B); s.lbl(B)
    def outlive(s, v, c, n):
        """value about to be stored in variable n: note when it comes from a region that n outlives"""
        c = F(c)
        if not s.hasreg or v.c is not None or not s.hasref(c): return v
        if n in s.inf.shared and '.' not in n: lim = lambda: '0'
        else:
            r = next((r for r in s.regs if not s.local_to(n, r[2])), None)
            if r is None: return v
            lim = lambda: s.op(f'add i64 {s.op(f"load i64, ptr {r[1]}")}, -8')
        return s.survive(v, c, lim)
    def survive(s, v, c, lim):
        c = F(c)
        if c.k == 'T':
            r = s.conv(v, c)
            for j, x in enumerate(c.a):
                if s.hasref(x): q = s.survive(s.val(s.op(f'extractvalue {s.lt(c)} {r}, {j}'), x), x, lim); r = s.op(f'insertvalue {s.lt(c)} {r}, {s.lt(x)} {q.r}, {j}')
            return V('T', r, c)
        if c.k == 'S':
            if s.window: v = V('S', s.call('i64', 'rt_own', f'i64 {v.r}'), c)
            s.call('void', 'rt_pinat', f'i64 {s.op(f"and i64 {v.r}, 34359738367")}', f'i64 {lim()}')
        elif v.r != '0': s.call('void', 'rt_pinat', f'i64 {s.op(f"shl i64 {s.op(f"zext i32 {v.r} to i64")}, 3")}', f'i64 {lim()}')
        return v
    def fresh(s, v, c):
        """value stored in a brand new object: only strings inside the input window need a copy"""
        c = F(c)
        if not s.window or v.c is not None: return v
        if c.k == 'S': return V('S', s.call('i64', 'rt_own', f'i64 {v.r}'), c)
        if c.k == 'T' and v.k == 'T':
            r = s.conv(v, c)
            for j, x in enumerate(c.a):
                if F(x).k in ('S', 'T'): q = s.fresh(s.val(s.op(f'extractvalue {s.lt(c)} {r}, {j}'), x), x); r = s.op(f'insertvalue {s.lt(c)} {r}, {s.lt(x)} {q.r}, {j}')
            return V('T', r, c)
        return v
    def into(s, h, v, c, oc):
        """value v of type c is stored inside object h of type oc"""
        c = F(c)
        if not s.hasreg or v.c is not None: return v
        if c.k == 'S': return V('S', s.call('i64', 'rt_kin', f'i32 {h}', f'i64 {v.r}', f'i32 {s.tid(oc)}'), c)
        if c.k == 'T':
            r = s.conv(v, c)
            for j, x in enumerate(c.a):
                if s.hasref(x): q = s.into(h, s.val(s.op(f'extractvalue {s.lt(c)} {r}, {j}'), x), x, oc); r = s.op(f'insertvalue {s.lt(c)} {r}, {s.lt(x)} {q.r}, {j}')
            return V('T', r, c)
        if c.k in REF and v.r != '0': s.call('void', 'rt_pinin', f'i32 {h}', f'i32 {v.r}', f'i32 {s.tid(oc)}')
        return v

    # ------------------------------------------------------------ statements
    def block(s, b):
        for x in b: s.stmt(x)
    def setvar(s, n, v):
        c = s.vcell(n)
        if c.k == 'V': raise Err(f'{n.split(".")[0]} has no value')
        if n in s.bind: del s.bind[n]
        if c.k in ('L', 'X', 'M') and v.k == 'h' and v.r in s.alive: s.valid(v.r)
        v = s.outlive(v, c, n); p = s.varp(n); r = s.conv(v, c); s.e(f'store {s.lt(c)} {r}, ptr {p}{s.tag("global") if p[0] == "@" else ""}'); s.keepview(p, r, c)
    def valid(s, h):
        """tell LLVM that this object exists: reading its header may be moved in front of loops"""
        if not s.o.small: s.decl.setdefault('llvm.assume', 'declare void @llvm.assume(i1)'); p = s.addr(h, 0); s.e(f'call void @llvm.assume(i1 true) [ "dereferenceable"(ptr {p}, i64 16), "align"(ptr {p}, i64 8) ]')
    def getvar(s, n):
        if n in s.bind: return s.bind[n]
        k = s.vkey(s.i, n)
        if k in s.const: return ci(s.const[k])
        if k in s.cstr: return V('S', s.lit(s.cstr[k]), C('S'), s.cstr[k])
        c = s.vcell(n); p = s.varp(n); g = s.tag("global") if p[0] == "@" else ""; v = s.val(s.op(f'load {s.lt(c)}, ptr {p}{g}'), c)
        if v.k == 'h' and s.stable(c, n): s.viewof[v.r] = {f: s.op(f'load i32, ptr {s.vslot(p, f)}{g}') for f in s.fields(c)}
        return v
    def assign(s, t, v, st):
        if t.k == 'var': return s.setvar(t.a[0], v)
        if t.k == 'tup':
            if v.k == 'T':
                for j, x in enumerate(t.a[0]): s.assign(x, s.val(s.op(f'extractvalue {s.lt(v.t)} {v.r}, {j}'), F(v.t).a[j]), st)
                return
            c = F(v.t); s.guard(s.op(f'icmp uge i64 {s.hlen(v.r)}, {len(t.a[0])}'), st, 0); d = s.hdr(v.r, 0); z = s.st(c.a[0])[1]
            for j, x in enumerate(t.a[0]): s.assign(x, s.loadp(s.addr(d, j*z), c.a[0]), st)
            return
        h, p, c = s.place(t); v = s.into(h, v, c, s.owner(t))
        if t.k == 'idx' and s.ty(t.a[0]).k == 'M': return s.storev(p, v, c)
        s.storep(p, v, c) if t.k != 'fld' else s.storef(p, v, c, t)
    def owner(s, t):
        """type of the object that directly contains place t"""
        c = s.ty(t.a[0])
        if t.k == 'idx' and c.k == 'L':
            for _ in t.a[1][1:]: c = F(c.a[0])
        return c
    def place(s, t):
        """(object, address, type) of an assignable place"""
        if t.k == 'fld':
            b = s.ex(t.a[0]); n = F(b.t).n; o, _ = s.layout(n); return b.r, s.addr(b.r, o[t.a[1]]), s.inf.fields[n][t.a[1]]
        x, ix = t.a; c = s.ty(x)
        if c.k == 'M': h = s.grown(x); k, kd, es = s.key(c, ix); a = s.call('i64', 'rt_mref', f'i32 {h.r}', f'i64 {k}', f'i64 {kd}', f'i64 {es}'); return h.r, s.op(f'getelementptr i8, ptr @H, i64 {a}'), c.a[1]
        if c.k == 'T': raise Err(f'line {t.ln}: tuples cannot be modified')
        h, p, c = s.elem(t); return h, p, c
    def loadf(s, p, c, e):
        c = F(c); t, z, x = s.st(c); r = s.op(f'load {t}, ptr {p}, align {4 if c.k == "T" else z}{s.ftag(e)}')
        return s.val(s.op(f'{x} {t} {r} to {s.lt(c)}') if x else r, c)
    def storef(s, p, v, c, e):
        c = F(c); t, z, x = s.st(c); r = s.conv(v, c)
        if x: r = s.op(f'{"fptrunc" if c.k == "f" else "trunc"} {s.lt(c)} {r} to {t}')
        s.e(f'store {t} {r}, ptr {p}, align {4 if c.k == "T" else z}{s.ftag(e)}')
    def ftag(s, e): return s.tag(f'{s.ty(e.a[0]).n}.{e.a[1]}')
    def kwords(s, c): return 3 if F(c).k == 'S' else s.words(c)                  # string keys carry their first 16 bytes
    def koff(s, c): return 2 if F(c).k == 'S' else 0
    def words(s, c): c = F(c); return sum(s.words(x) for x in c.a) if c.k == 'T' else 1
    def storev(s, p, v, c, off=0):
        """map values: one 8 byte word per component"""
        c = F(c)
        if c.k == 'T':
            r = s.conv(v, c)
            for j, x in enumerate(c.a): s.storev(p, s.val(s.op(f'extractvalue {s.lt(c)} {r}, {j}'), x), x, off); off += s.words(x)
            return
        q = s.op(f'getelementptr i64, ptr {p}, i64 {off}') if off else p; r = s.conv(v, c); t = s.lt(c)
        if t == 'i32': r = s.op(f'zext i32 {r} to i64'); t = 'i64'
        s.e(f'store {t} {r}, ptr {q}, align 8{s.tag("map")}')
    def loadv(s, p, c, off=0):
        c = F(c)
        if c.k == 'T':
            r = 'undef'
            for j, x in enumerate(c.a): r = s.op(f'insertvalue {s.lt(c)} {r}, {s.lt(x)} {s.loadv(p, x, off).r}, {j}'); off += s.words(x)
            return V('T', r, c)
        q = s.op(f'getelementptr i64, ptr {p}, i64 {off}') if off else p; t = s.lt(c)
        if t == 'i32': return s.val(s.op(f'trunc i64 {s.op(f"load i64, ptr {q}, align 8{s.tag("map")}")} to i32'), c)
        return s.val(s.op(f'load {t}, ptr {q}, align 8{s.tag("map")}'), c)
    def key(s, c, ix):
        """(key word or address, kind, words per entry) for a map access"""
        kc = F(c.a[0]); vs = [s.ex(i) for i in ix]; es = s.words(c.a[1])
        if kc.k == 'T':
            n = len(kc.a)
            if any(F(x).k in ('S', 'T', 'f') for x in kc.a): raise Err(f'line {ix[0].ln}: map keys can be numbers, strings, objects or tuples of whole numbers')
            vs = vs if len(vs) > 1 else [s.val(s.op(f'extractvalue {s.lt(vs[0].t)} {vs[0].r}, {j}'), F(vs[0].t).a[j]) for j in range(n)]; p = s.slot(f'[{n} x i64]')
            for j, v in enumerate(vs): s.e(f'store i64 {s.conv(v, C("i"))}, ptr {s.op(f"getelementptr i64, ptr {p}, i64 {j}")}')
            return s.op(f'ptrtoint ptr {p} to i64'), n+1, n+es
        v = vs[0]; return (s.op(f'bitcast double {s.conv(v, kc)} to i64') if kc.k == 'f' else s.conv(v, C('i'))), int(kc.k == 'S'), s.kwords(kc)+es
    def stmt(s, x):
        k, a = x.k, x.a
        if k == 'set':
            tg, es = a
            if len(tg) == 1 and s.isdir(tg[0]): return s.dirfill(tg[0].a[0], es[0])
            if len(es) == 1 and es[0].rec and s.lastonly(es[0]): return
            if len(tg) > 1 and len(es) == 1: return s.assign(N('tup', tg, ln=x.ln), s.ex(es[0]), x)
            vs = [s.ex(e) for e in es]
            for t, v in zip(tg, vs): s.assign(t, v, x)
        elif k == 'aug': s.aug(x)
        elif k == 'expr': s.show(a[0], True)
        elif k == 'if':
            c = s.ex(a[0])
            if c.c is not None: return s.block(a[1] if c.c else a[2])
            A, B, E = s.lab(), s.lab(), s.lab(); s.br(s.b1(c), A, B if a[2] else E); s.lbl(A); sb = dict(s.bind); s.block(a[1]); s.jmp(E); s.merge(sb)
            if a[2]: s.lbl(B); s.block(a[2]); s.jmp(E); s.merge(sb)
            s.lbl(E)
        elif k == 'while':
            H, B, NX, E = s.lab(), s.lab(), s.lab(), s.lab(); s.unbind(a[1]); r = s.enter(x, a[1]); s.open(r) if r else None; s.jmp(H); s.lbl(H); s.br(s.b1(s.ex(a[0])), B, E); s.lbl(B); s.loops.append((NX, E, r, len(s.regs))); sb = dict(s.bind); s.block(a[1]); s.merge(sb); s.loops.pop()
            s.jmp(NX); s.lbl(NX); s.reset(r); s.jmp(H); s.lbl(E); s.leave(r)
        elif k == 'for':
            if not s.wantregion(s.i, x) and s.unrolled(a[0], a[1], lambda: s.block(a[1])): return
            s.unbind(a[1]); E = s.lab(); r = s.enter(x, a[1])
            def body(nx):
                s.loops.append((nx, E, r, len(s.regs))); s.block(a[1]); s.loops.pop()
            s.gens(a[0], body, a[1], r); s.jmp(E); s.lbl(E); s.leave(r)
        elif k in ('break', 'continue'):
            if not s.loops: raise Err(f'line {x.ln}: {k} outside a loop')
            nx, en, r, d = s.loops[-1]
            for q in reversed(s.regs[d:]): s.leave(q, False)
            s.jmp(en if k == 'break' else nx); s.dead()
        elif k == 'return':
            c = F(s.i.ret); v = s.ex(a[0]) if a[0] is not None else VOID
            r = s.conv(v, c) if c.k not in ('V', None) else None; lr = [q for q in s.regs if q is not s.freg]
            if lr: s.leave(lr[0], False)
            if s.freg: r = s.finish(V('', r, c) if r is not None and s.hasref(c) else None) or r
            s.e('ret void' if r is None else f'ret {s.lt(c)} {r}')
            s.dead()
        else: raise Err(f'line {x.ln}: {k}')
    def finish(s, ret):
        """end of a function region: drop its garbage, keep the result"""
        O, X = s.lab(), s.lab(); op = s.freg[3]
        if ret is None:
            s.br(s.op(f'load i1, ptr {op}'), O, X); s.lbl(O); A, B = s.lab(), s.lab(); s.e(f'br i1 {s.call("i1", "rt_iter")}, label %{A}, label %{B}, !prof !{s.unlikely()}'); s.lbl(A); s.collect(None); s.jmp(B); s.lbl(B); s.leave(s.freg, False); s.jmp(X); s.lbl(X); return None
        p = s.slot(s.lt(ret.t)); s.e(f'store {s.lt(ret.t)} {ret.r}, ptr {p}'); s.br(s.op(f'load i1, ptr {op}'), O, X); s.lbl(O); A, B = s.lab(), s.lab(); s.e(f'br i1 {s.call("i1", "rt_big")}, label %{A}, label %{B}, !prof !{s.unlikely()}'); s.lbl(A); s.e(f'store {s.lt(ret.t)} {s.collect(None, ret)}, ptr {p}'); s.jmp(B); s.lbl(B); s.leave(s.freg, False); s.jmp(X); s.lbl(X); return s.op(f'load {s.lt(ret.t)}, ptr {p}')
    def nest(s, gs, cur=None, limit=32):
        """all index tuples of a loop nest with constant bounds, or None if there are too many or they are unknown"""
        if not gs: return [dict(cur or {})]
        g = gs[0]; cur = cur or {}
        if g.k != 'rng': return None
        def ev(e):
            if e.k == 'var' and e.a[0] in cur: return cur[e.a[0]]
            if e.k == 'dim' and s.isdir(e.a[0]): return s.dir[s.vkey(s.i, e.a[0].a[0])][0][e.a[1]]
            if e.k == 'bin' and e.a[0] in '+-' and len(e.a[0]) == 1: x, y = ev(e.a[1]), ev(e.a[2]); return None if x is None or y is None else x+y if e.a[0] == '+' else x-y
            if e.k == 'var' and e.a[0] in s.bind and s.bind[e.a[0]].c is not None: return s.bind[e.a[0]].c
            return s.ceval(s.i, e)
        lo, hi, st = ev(g.a[1]), ev(g.a[2]), 1 if g.a[3] is None else ev(g.a[3])
        if None in (lo, hi, st) or not all(isinstance(q, int) for q in (lo, hi, st)) or st == 0: return None
        r = []; v = range(lo, hi+(bool(g.a[4]) if st > 0 else -bool(g.a[4])), st)
        if len(v) > limit: return None
        for i in v:
            q = s.nest(gs[1:], {**cur, g.a[0]: i}, limit)
            if q is None or len(r)+len(q) > limit: return None
            r += q
        return r
    def unrolled(s, gs, body, run):
        """loops with few constant iterations are written out; indices become constants and checks disappear"""
        if s.o.small or s.nokern: return False
        it = s.nest(gs); names = {g.a[0] for g in gs if g.k == 'rng'}; size = sum(1 for _ in walk(body))
        if it is None or len(it)*size > 1500 or names & s.assigned_in(body) or any(n.k in ('break', 'continue', 'while', 'return') or n.k in ('for', 'comp', 'red') and not s.nested(n, names) for n in walk(body)): return False
        s.unbind(body)
        for ix in it:
            sb = dict(s.bind)
            for n, v in ix.items(): s.bind[n] = ci(v)
            run(); s.bind = {k: v for k, v in s.bind.items() if k not in ix}; s.merge(sb)
        return True
    def nested(s, n, names):
        """inner loop with constant bounds, given that the outer indices are constants"""
        gs = n.a[1] if n.k == 'red' else n.a[0]; sb = s.bind; s.bind = {**sb, **{k: ci(1) for k in names}}; r = s.nest(gs) is not None; s.bind = sb; return r
    def merge(s, sb): s.bind = {k: v for k, v in sb.items() if k in s.bind}
    def unbind(s, b):
        for n in walk(b):
            if n.k in ('set', 'aug'):
                for t in (n.a[0] if n.k == 'set' else [n.a[0]]):
                    for q in ([t] if t.k == 'var' else t.a[0] if t.k == 'tup' else []):
                        if q.k == 'var' and q.a[0] in s.bind: v = s.bind.pop(q.a[0]); s.e(f'store {s.lt(s.vcell(q.a[0]))} {s.conv(v, s.vcell(q.a[0]))}, ptr {s.varp(q.a[0])}')
    def aug(s, x):
        t, o, e = x.a; c = s.ty(t)
        if o == 'push': v = s.ex(e); return s.push(s.grown(t).r, v, c)
        if o == 'extend': b = s.ex(e); a = s.grown(t); s.call('void', 'rt_extend', f'i32 {a.r}', f'i32 {b.r}', f'i64 {s.st(c.a[0])[1]}'); return s.call('void', 'rt_pinlist', f'i32 {a.r}', f'i32 {s.tid(c)}') if s.hasreg and s.hasref(c.a[0]) else None
        if t.k == 'var':
            n = t.a[0]
            if c.k == 'S' and o == '+':
                v = s.ex(e); s.setvar(n, V('S', s.call('i64', 'rt_app', f'i64 {s.getvar(n).r}', f'i64 {v.r}'), C('S'))); return
            v = s.ex(e); return s.setvar(n, s.arith(o, s.getvar(n), v, t, e, x))
        if t.k == 'idx' and s.ty(t.a[0]).k == 'M' or t.k in ('fld', 'idx'):
            v = s.ex(e); h, p, c = s.place(t); m = t.k == 'idx' and s.ty(t.a[0]).k == 'M'
            old = s.loadv(p, c) if m else s.loadf(p, c, t) if t.k == 'fld' else s.loadp(p, c); r = s.into(h, s.arith(o, old, v, t, e, x), c, s.owner(t))
            s.storev(p, r, c) if m else s.storef(p, r, c, t) if t.k == 'fld' else s.storep(p, r, c)
    def push(s, h, v, c):
        ec = F(c.a[0]); z = s.st(ec)[1]; v = s.into(h, v, ec, c); n = s.hdr(h, 1); G, P = s.lab(), s.lab(); full = s.op(f'icmp eq i32 {n}, {s.hdr(h, 2)}'); s.e(f'br i1 {full}, label %{G}, label %{P}, !prof !{s.unlikely()}')
        s.lbl(G); s.call('void', 'rt_grow', f'i32 {h}', f'i64 {s.op(f"zext i32 {s.op(f"add i32 {n}, 1")} to i64")}', f'i64 {z}'); s.jmp(P); s.lbl(P)
        s.storep(s.at(s.hdr(h, 0), s.op(f'zext i32 {n} to i64'), ec), v, ec); s.e(f'store i32 {s.op(f"add i32 {n}, 1")}, ptr {s.addr(h, 4)}, align 4{s.tag("hdr")}')
    def unlikely(s):
        if 'unlikely' not in s.tags: s.tags['unlikely'] = len(s.md); s.md.append(f'!{len(s.md)} = !{{!"branch_weights", i32 1, i32 1048576}}')
        return s.tags['unlikely']
    def at(s, d, i, c): t = s.st(c)[0]; return s.op(f'getelementptr {t}, ptr {s.addr(d)}, i64 {i}')

    # ------------------------------------------------------------ loops
    def assigned_in(s, b): return {q.a[0] for n in walk(b) if n.k in ('set', 'aug') for t in (n.a[0] if n.k == 'set' else [n.a[0]]) for q in ([t] if t.k == 'var' else t.a[0] if t.k == 'tup' else []) if q.k == 'var'}
    def forrange(s, lo, hi, st, body, md='', down=False):
        """counted loop over i64 operands; body(index, next_label)"""
        p = s.slot('i64'); B, NX, E = s.lab(), s.lab(), s.lab(); s.e(f'store i64 {lo}, ptr {p}'); cc = 'sgt' if down else 'slt'
        if (s.nokern or s.coldnest) and not md: md = s.coldloop()
        s.br(s.op(f'icmp {cc} i64 {lo}, {hi}'), B, E); s.lbl(B); i = s.op(f'load i64, ptr {p}'); body(i, NX); s.jmp(NX); s.lbl(NX); j = s.op(f'add nsw i64 {s.op(f"load i64, ptr {p}")}, {st}'); s.e(f'store i64 {j}, ptr {p}'); s.br(s.op(f'icmp {cc} i64 {j}, {hi}'), B, E, md); s.lbl(E); return p
    def coldloop(s):
        """loops of a fallback path: small code, no vectors"""
        a = len(s.md); s.md += [f'!{a} = distinct !{{!{a}, !{a+1}, !{a+2}}}', f'!{a+1} = !{{!"llvm.loop.unroll.disable"}}', f'!{a+2} = !{{!"llvm.loop.vectorize.enable", i1 false}}']; return f', !llvm.loop !{a}'
    def bound(s, e, inc, up=True):
        v = s.ex(e)
        if v.k == 'f': r = s.fpi('floor' if inc else 'ceil', v.r)
        else: r = s.i64(v)
        return s.op(f'add nsw i64 {r}, 1') if inc else r
    def fpi(s, f, r): return s.op(f'call i64 @llvm.fptosi.sat.i64.f64(double {s.call("double", f"llvm.{f}.f64", f"double {r}")})') if not s.decl.setdefault('fptosi', 'declare i64 @llvm.fptosi.sat.i64.f64(double)') is None else ''
    coldnest = None
    def gens(s, gs, body, bnode, region=None, idx=None, md='', first=True):
        """loop nest; a nest that runs once and is over in microseconds gets compact code"""
        if first and s.coldnest is None:
            s.coldnest = not s.loops and not s.i.hot and work(s, N('for', gs, bnode)) < 1 << 15
            try: return s.nestgens(gs, body, bnode, region, idx, md, first)
            finally: s.coldnest = None
        return s.nestgens(gs, body, bnode, region, idx, md, first)
    def nestgens(s, gs, body, bnode, region=None, idx=None, md='', first=True):
        """loop nest; body(next_label) runs in the innermost loop.  idx collects zero based positions (for matrices)"""
        if not gs: return body(s.cont)
        g, rest = gs[0], gs[1:]
        def inner(nx):
            sv = s.cont if hasattr(s, 'cont') else None; s.cont = nx; s.gens(rest, body, bnode, None, idx, md, False); s.cont = sv
        if g.k == 'if':
            if region and first: raise Err(f'line {g.ln}: start with a generator')
            A, B = s.lab(), s.lab(); s.br(s.b1(s.ex(g.a[0])), A, B); s.lbl(A); sb = dict(s.bind); s.gens(rest, body, bnode, None, idx, md, False); s.jmp(B); s.lbl(B); s.merge(sb); return
        sb = dict(s.bind); sf = set(s.safe); asg = s.assigned_in([rest, bnode])
        def put(n, v):
            c = s.vcell(n)
            if n in asg: r = s.conv(v, c); s.e(f'store {s.lt(c)} {r}, ptr {s.varp(n)}'); s.keepview(s.varp(n), r, c)
            else:
                s.bind[n] = v
                if v.k == 'h' and s.stable(c): s.viewof[v.r] = s.look(v.r, c)
        def step(f):
            """run f as loop body with the region reset at its end"""
            def b(i, nx):
                if not (region and first): return f(i, nx)
                L = s.lab(); f(i, L); s.jmp(L); s.lbl(L); s.reset(region)
            return b
        if g.k == 'rng':
            n, lo, hi, st, inc = g.a; dn = st is not None and st.k == 'num' and st.a[0] < 0; L = s.i64(s.ex(lo))
            if dn: h = s.ex(hi); H = s.fpi('floor', h.r) if h.k == 'f' else s.i64(h); H = s.op(f'sub nsw i64 {H}, 1') if inc else H
            else: H = s.bound(hi, inc)
            T = s.i64(s.ex(st)) if st else '1'
            if st and not dn and st.k != 'num': s.guard(s.op(f'icmp sgt i64 {T}, 0'), g, 3)
            if region and first: s.open(region)
            lim = s.presafe(n, g, L, H, rest, bnode, asg) if n not in asg and not dn else []; H2 = H
            for (m, c), ln, e in lim:                            # first i with m*i+c >= ln
                x = s.op(f'add i64 {ln}, {m-1-c}') if m-1-c else ln; H2 = s.call('i64', 'llvm.smin.i64', f'i64 {H2}', f'i64 {s.op(f"sdiv i64 {x}, {m}") if m > 1 else x}')
            def f(i, nx):
                put(n, V('i', i, s.vcell(n)))
                if idx is not None: idx.append(i if L == '0' and T == '1' else s.op(f'sdiv i64 {s.op(f"sub i64 {i}, {L}")}, {T}'))
                inner(nx)
                if idx is not None: idx.pop()
            def loop():
                p = s.forrange(L, H2, T, step(f), md if not any(q.k != 'if' for q in rest) else '', dn)
                if not lim: return
                i = s.op(f'load i64, ptr {p}'); end = s.op(f'icmp sge i64 {i}, {H}')          # ended before its real end: the next index is the invalid one
                for (m, c), ln, e in lim: s.guard(s.op(f'or i1 {end}, {s.op(f"icmp slt i64 {s.op(f"add i64 {s.op(f"mul i64 {i}, {m}") if m > 1 else i}, {c}")}, {ln}")}'), e, 0)
            soft = s.soften(n, L, H, rest, bnode, asg) if n not in asg and not dn and not region else None
            if soft:                                              # accesses behind conditions: if all of them fit, a loop without any checks
                A, B, E = s.lab(), s.lab(), s.lab(); s.br(soft[0], A, B); s.lbl(A); keep = set(s.safe); s.safe |= soft[1]; loop(); s.safe = keep; s.jmp(E); s.lbl(B); loop(); s.jmp(E); s.lbl(E)
            else: loop()
        else: lb, s.loopbody = s.loopbody, [rest, bnode]; s.each(g, step, put, inner, md if not any(q.k != 'if' for q in rest) else '', region if first else None); s.loopbody = lb
        s.bind = {k: v for k, v in sb.items() if k not in asg}; s.safe = sf
    def each(s, g, step, put, inner, md, region):
        ns, x = g.a; c = s.ty(x)
        if len(ns) == 2 and x.k == 'var' and x.a[0] in ('lines', 'words', 'ints') and not s.isvar(s.i, x.a[0]):     # numbered input
            cnt = s.slot('i64'); s.e(f'store i64 0, ptr {cnt}'); inn = inner
            def inner(nx): i = s.op(f'load i64, ptr {cnt}'); s.e(f'store i64 {s.op(f"add nuw nsw i64 {i}, 1")}, ptr {cnt}'); put(ns[0], V('i', i, C('i', 32))); inn(nx)
        if x.k == 'var' and x.a[0] in ('lines', 'words') and not s.isvar(s.i, x.a[0]):      # streaming input
            p = s.slot('i64'); s.open(region) if region else None; H, B, NX, E = s.lab(), s.lab(), s.lab(), s.lab(); s.jmp(H); s.lbl(H); s.br(s.call('i1', 'rt_token', f'i32 {int(x.a[0] == "lines")}', f'i1 {"false" if region else "true"}', f'ptr {p}'), B, E); s.lbl(B)
            step(lambda i, nx: (put(ns[-1], V('S', s.op(f'load i64, ptr {p}'), C('S'))), inner(nx)))(None, NX); s.jmp(NX); s.lbl(NX); s.jmp(H); s.lbl(E); return
        if x.k == 'var' and x.a[0] == 'ints' and not s.isvar(s.i, 'ints'):
            p = s.slot('i64'); s.open(region) if region else None; H, B, NX, E = s.lab(), s.lab(), s.lab(), s.lab(); s.jmp(H); s.lbl(H); s.br(s.call('i1', 'rt_nextint', f'ptr {p}', f'i64 {g.ln}'), B, E); s.lbl(B)
            step(lambda i, nx: (put(ns[-1], V('i', s.op(f'load i64, ptr {p}'), C('i', 63))), inner(nx)))(None, NX); s.jmp(NX); s.lbl(NX); s.jmp(H); s.lbl(E); return
        if s.isdir(x):
            k = s.vkey(s.i, x.a[0]); z, ec, _, _ = s.dir[k]; n = z[0]*(z+(1,))[1]; s.open(region) if region else None; p = s.dirptr(k)
            def f(i, nx):
                if len(ns) == 2: put(ns[0], V('i', i, C('i', 32)))
                put(ns[-1], s.loadp(s.dirat(k, i, p), ec)); inner(nx)
            return s.forrange('0', str(n), '1', step(f), md)
        if x.k == 'lit' and c.k == 'L' and 0 < len(x.a[0]) <= 32 and not s.o.small:
            ec = F(c.a[0]); vs = [s.ex(q) for q in x.a[0]]; t = s.st(ec)[0]; p = s.slot(f'[{len(vs)} x {t}]'); at = lambda i: s.op(f'getelementptr {t}, ptr {p}, i64 {i}'); s.open(region) if region else None
            for j, q in enumerate(vs): s.storep(at(j), s.fresh(q, ec), ec)
            des = ec.k == 'T' and not ec.n and len(ns) > 1 and len(ec.a) == len(ns)
            def f(i, nx):
                q = s.loadp(at(i), ec)
                if des:
                    for n, z, j in zip(ns, ec.a, range(9)): put(n, s.val(s.op(f'extractvalue {s.lt(ec)} {q.r}, {j}'), z))
                else:
                    if len(ns) == 2: put(ns[0], V('i', i, C('i', 32)))
                    put(ns[-1], q)
                inner(nx)
            return s.forrange('0', str(len(vs)), '1', step(f), md)
        v = s.ex(x); s.open(region) if region else None
        if c.k == 'S':
            n = s.op(f'lshr i64 {v.r}, 35'); d = s.op(f'getelementptr i8, ptr @H, i64 {s.op(f"and i64 {v.r}, 34359738367")}')
            def f(i, nx):
                if len(ns) == 2: put(ns[0], V('i', i, C('i', 32)))
                put(ns[-1], V('i', s.op(f'zext i8 {s.op(f"load i8, ptr {s.op(f"getelementptr i8, ptr {d}, i64 {i}")}{s.tag("chr")}")} to i64'), C('i', 8))); inner(nx)
            return s.forrange('0', n, '1', step(f), md)
        if c.k == 'M':
            bits = not s.o.small and not s.remaps(s.i, [q for q in s.loopbody], c)
            if bits: H, NX, E, i, q = s.mapbits(v.r, c)
            else: p = s.slot('i64'); s.e(f'store i64 0, ptr {p}'); H, B, NX, E = s.lab(), s.lab(), s.lab(), s.lab(); s.jmp(H); s.lbl(H); i, q = s.mapslot(v.r, c, s.op(f'load i64, ptr {p}')); s.br(s.op(f'icmp sge i64 {i}, 0'), B, E); s.lbl(B)
            def f(_, nx):
                put(ns[0], s.loadv(q, c.a[0], s.koff(c.a[0])) if F(c.a[0]).k != 'f' else V('f', s.op(f'load double, ptr {q}'), c.a[0]))
                if len(ns) == 2: put(ns[1], s.loadv(q, c.a[1], s.kwords(c.a[0])))
                inner(nx)
            step(f)(None, NX); s.jmp(NX); s.lbl(NX)
            if not bits: s.e(f'store i64 {s.op(f"add i64 {i}, 1")}, ptr {p}')
            s.jmp(H); s.lbl(E); return
        ec = F(c.a[0]); des = ec.k == 'T' and not ec.n and len(ns) > 1 and len(ec.a) == len(ns)
        def elem(i):
            q = s.loadp(s.at(s.hdr(v.r, 0), i, ec), ec)
            if des:
                for j, n in enumerate(ns): put(n, s.val(s.op(f'extractvalue {s.lt(ec)} {q.r}, {j}'), ec.a[j]))
            else:
                if len(ns) == 2: put(ns[0], V('i', i, C('i', 32)))
                put(ns[-1], q)
        if c.k == 'X': return s.forrange('0', s.op(f'mul i64 {s.hlen(v.r)}, {s.op(f"zext i32 {s.hdr(v.r, 3)} to i64")}'), '1', step(lambda i, nx: (elem(i), inner(nx))), md)
        p = s.slot('i64'); s.e(f'store i64 0, ptr {p}'); H, B, NX, E = s.lab(), s.lab(), s.lab(), s.lab(); s.br(s.op(f'icmp ne i64 {s.hlen(v.r)}, 0'), B, E); s.lbl(B); i = s.op(f'load i64, ptr {p}')
        step(lambda _, nx: (elem(i), inner(nx)))(None, NX); s.jmp(NX); s.lbl(NX); j = s.op(f'add nuw nsw i64 {i}, 1'); s.e(f'store i64 {j}, ptr {p}'); s.br(s.op(f'icmp ult i64 {j}, {s.hlen(v.r)}'), B, E, md); s.lbl(E)
    def mapslot(s, h, c, i):
        """(number, address) of the next used map slot from i on"""
        es = s.kwords(c.a[0])+s.words(c.a[1]); kc = F(c.a[0]); j = s.call('i64', 'rt_mnext', f'i32 {h}', f'i64 {i}', f'i64 {len(kc.a)+1 if kc.k == "T" else int(kc.k == "S")}', f'i64 {es}'); return j, s.op(f'getelementptr i64, ptr {s.addr(s.hdr(h, 0))}, i64 {s.op(f"mul i64 {j}, {es}")}')
    def mapbits(s, h, c):
        """loop over a map that its body does not change: follow the occupancy bits of 64 slots at a time"""
        p, w = s.slot('i64'), s.slot('i64'); s.e(f'store i64 0, ptr {p}'); s.e(f'store i64 0, ptr {w}'); H, G, B, NX, E = (s.lab() for _ in range(5)); es = s.kwords(c.a[0])+s.words(c.a[1]); kc = F(c.a[0])
        s.jmp(H); s.lbl(H); m = s.op(f'load i64, ptr {w}'); s.br(s.op(f'icmp ne i64 {m}, 0'), B, G); s.lbl(G)
        r = s.call('{ i64, i64 }', 'rt_mocc', f'i32 {h}', f'i64 {s.op(f"load i64, ptr {p}")}', f'i64 {len(kc.a)+1 if kc.k == "T" else int(kc.k == "S")}', f'i64 {es}'); z = s.op(f'extractvalue {{ i64, i64 }} {r}, 0')
        s.e(f'store i64 {z}, ptr {w}'); s.e(f'store i64 {s.op(f"extractvalue {{ i64, i64 }} {r}, 1")}, ptr {p}'); s.br(s.op(f'icmp ne i64 {z}, 0'), H, E); s.lbl(B)
        i = s.op(f'add i64 {s.op(f"sub i64 {s.op(f"load i64, ptr {p}")}, 64")}, {s.call("i64", "llvm.cttz.i64", f"i64 {m}", "i1 true")}'); s.e(f'store i64 {s.op(f"and i64 {m}, {s.op(f"add i64 {m}, -1")}")}, ptr {w}')
        return H, NX, E, i, s.op(f'getelementptr i64, ptr {s.addr(s.hdr(h, 0))}, i64 {s.op(f"mul i64 {i}, {es}")}')
    def remaps(s, i, x, c, seen=None):
        """may code x insert into or delete from a map of alias class c?"""
        seen = set() if seen is None else seen; me = id(F(c)); is_ = lambda q: id(F(i.ty.get(id(q)))) == me or q.k == 'var' and any(id(F(v.vars[q.a[0]])) == me for v in (i, s.inf.main) if q.a[0] in v.vars)
        for q in walk(x):
            for t in (q.a[0] if q.k == 'set' else [q.a[0]] if q.k == 'aug' else [q.a[1][0]] if q.k == 'call' and id(q) not in i.calls and q.a[0] in ('push', 'insert', 'del', 'clear', 'resize', 'pop') else []):
                for y in walk(t):
                    if y.k == 'idx' and is_(y.a[0]) or y is t and is_(y): return True
            if q.k == 'call' and id(q) in i.calls and id(i.calls[id(q)]) not in seen:
                j = i.calls[id(q)]; seen.add(id(j))
                if s.remaps(j, j.f['body'], c, seen): return True
        return False
    loopbody = ()
    def eachslot(s, h, c, f):
        """f(running number, slot address) for every map entry"""
        if not s.o.small:
            k = s.slot('i64'); s.e(f'store i64 0, ptr {k}'); H, NX, E, i, q = s.mapbits(h, c); n = s.op(f'load i64, ptr {k}'); f(n, q); s.jmp(NX); s.lbl(NX); s.e(f'store i64 {s.op(f"add i64 {n}, 1")}, ptr {k}'); s.jmp(H); s.lbl(E); return
        p, k = s.slot('i64'), s.slot('i64'); s.e(f'store i64 0, ptr {p}'); s.e(f'store i64 0, ptr {k}'); H, B, E = s.lab(), s.lab(), s.lab(); s.jmp(H); s.lbl(H); i, q = s.mapslot(h, c, s.op(f'load i64, ptr {p}')); s.br(s.op(f'icmp sge i64 {i}, 0'), B, E); s.lbl(B)
        n = s.op(f'load i64, ptr {k}'); f(n, q); s.e(f'store i64 {s.op(f"add i64 {i}, 1")}, ptr {p}'); s.e(f'store i64 {s.op(f"add i64 {n}, 1")}, ptr {k}'); s.jmp(H); s.lbl(E)
    def mlen(s, h): return s.op(f'zext i32 {s.op(f"and i32 {s.hdr(h, 1)}, 2147483647")} to i64')
    def growing(s, i, x, seen=None):
        """types of lists that code x may make longer, including the functions it calls"""
        seen = set() if seen is None else seen; r = set()
        for q in walk(x):
            if q.k == 'aug' and q.a[1] == '+' and F(i.ty.get(id(q.a[0]))).k == 'L': r.add(show(i.ty.get(id(q.a[0]))))
            elif q.k == 'call' and id(q) in i.calls:
                c = i.calls[id(q)]
                if id(c) not in seen: seen.add(id(c)); r |= s.growing(c, c.f['body'], seen)
            elif q.k == 'call' and q.a[0] in ('push', 'insert', 'resize'): r.add(show(i.ty.get(id(q.a[1][0]))))
        return r
    def fixedlen(s, e):
        """no code in the program can shorten the list, string or matrix e"""
        c = s.ty(e); return c.k in ('X', 'S') or c.k == 'L' and (not s.inf.shrinks or id(c) not in s.mut)
    def soften(s, n, L, H, rest, body, asg):
        """index checks that only some iterations perform: (condition that they can never fail, what it proves), or None"""
        nodes = list(walk([rest, body]))
        if s.o.small or s.nokern or s.coldnest or len(nodes) > 120 or any(q.k in ('for', 'while', 'red', 'comp', 'redarr', 'slice') or q.k == 'call' and id(q) in s.i.calls for q in nodes): return None
        ok = None; keys = set(); grow = None
        for e in nodes:
            if e.k != 'idx' or e.a[0].k != 'var' or e.a[0].a[0] in asg or s.ty(e.a[0]).k not in ('L', 'X', 'S') or not s.fixedlen(e.a[0]): continue
            for d, q in enumerate(e.a[1]):
                a = e.a[0].a[0]; o = s.offset(q, n)
                if d and s.ty(e.a[0]).k != 'X' or o is None or (a, d, n, o) in s.safe or (a, d, n, o) in keys: continue
                if grow is None: grow = s.growing(s.i, [rest, body])
                dk = s.dir.get(s.vkey(s.i, a))
                if dk is None and show(s.ty(e.a[0])) in grow: continue
                v = s.getvar(a) if dk is None else None; ln = str(dk[0][d]) if v is None else s.op(f'lshr i64 {v.r}, 35') if F(v.t).k == 'S' else s.hlen(v.r) if d == 0 else s.op(f'zext i32 {s.hdr(v.r, 3)} to i64')
                at = lambda i: s.op(f'add i64 {s.op(f"mul i64 {i}, {o[0]}")}, {o[1]}'); c = s.op(f'and i1 {s.op(f"icmp sge i64 {at(L)}, 0")}, {s.op(f"icmp slt i64 {at(s.op(f"sub i64 {H}, 1"))}, {ln}")}'); ok = c if ok is None else s.op(f'and i1 {ok}, {c}'); keys.add((a, d, n, o))
        return (ok, keys) if keys else None
    def presafe(s, n, g, L, H, rest, body, asg):
        """index checks for a[n+c] that every iteration performs become part of the loop bound.  Returns (array, largest offset, length, expression)"""
        found = {}; lim = []
        def scan(e):
            """visit unconditionally evaluated expressions"""
            if isinstance(e, (list, tuple)):
                for q in e: scan(q)
                return
            if not isinstance(e, N): return
            if e.k == 'idx' and e.a[0].k == 'var' and e.a[0].a[0] not in asg and s.ty(e.a[0]).k in ('L', 'X', 'S') and s.fixedlen(e.a[0]):
                for d, q in enumerate(e.a[1]):
                    if d and s.ty(e.a[0]).k != 'X': break
                    o = s.offset(q, n)
                    if o is not None: found.setdefault((e.a[0].a[0], d, o[0]), {})[o] = (e, q)
            if e.k == 'cond': return scan(e.a[0])
            if e.k == 'bin' and e.a[0] in ('and', 'or'): return scan(e.a[1])
            if e.k in ('red', 'comp', 'block', 'fmt'): return
            scan(e.a)
        stm = body if isinstance(body, list) else (body.a[0]+[body.a[1]] if body.k == 'block' else [body])
        if not rest:
            for st in stm:
                if isinstance(st, N) and st.k in ('if', 'while', 'for'):
                    if st.k in ('if', 'while'): scan(st.a[0])
                    if any(q.k in ('break', 'continue', 'return') for q in walk(st)): break
                    if any(q.k in ('call',) for q in walk(st)): pass
                    continue
                if isinstance(st, N) and st.k in ('break', 'continue', 'return'): break
                scan(st.a if st.k in ('set', 'aug', 'expr') else st)
        elif rest[0].k == 'if': scan(rest[0].a[0])
        elif rest[0].k == 'rng': scan([q for q in rest[0].a[1:4] if q is not None])
        own = g.a[2]                                             # x<len a, or range inferred from a
        if g.a[1].k == 'num' and g.a[1].a[0] >= 0 and not g.a[4]:
            if own.k == 'dim' and own.a[0].k == 'var' and own.a[0].a[0] not in asg and s.fixedlen(own.a[0]): s.safe.add((own.a[0].a[0], own.a[1], n, (1, 0)))
            if own.k == 'call' and own.a[0] == 'len' and own.a[1][0].k == 'var' and own.a[1][0].a[0] not in asg and s.ty(own.a[1][0]).k in ('L', 'S') and s.fixedlen(own.a[1][0]): s.safe.add((own.a[1][0].a[0], 0, n, (1, 0)))
        grow = s.growing(s.i, [rest, body]) if found else ()
        for (a, d, m), os in found.items():
            if grow and s.dir.get(s.vkey(s.i, a)) is None and show(s.ty(next(iter(os.values()))[0].a[0])) in grow: continue
            os = {o: e for o, e in os.items() if (a, d, n, o) not in s.safe}
            if not os: continue
            dk = s.dir.get(s.vkey(s.i, a)); v = s.getvar(a) if dk is None else None; ln = str(dk[0][d]) if v is None else s.op(f'lshr i64 {v.r}, 35') if F(v.t).k == 'S' else s.hlen(v.r) if d == 0 else s.op(f'zext i32 {s.hdr(v.r, 3)} to i64'); e = next(iter(os.values()))[0]
            lo, hi = min(o[1] for o in os), max(o[1] for o in os); at = lambda i, c: s.op(f'add i64 {s.op(f"mul i64 {i}, {m}") if m > 1 else i}, {c}')
            if not (L.isdigit() and m*int(L)+lo >= 0): s.guard(s.op(f'or i1 {s.op(f"icmp sge i64 {at(L, lo)}, 0")}, {s.op(f"icmp sge i64 {L}, {H}")}'), e, 0)
            lim.append(((m, hi), ln, e))
            for o in os: s.safe.add((a, d, n, o))
        return lim
    def offset(s, q, n):
        """(m, c) if index q is m*n+c with constants m > 0 and c"""
        if q.k == 'var': return (1, 0) if q.a[0] == n else None
        if q.k != 'bin' or q.a[0] not in ('+', '-', '*', '<<'): return None
        o, x, y = q.a; f, k = s.offset(x, n), s.ceval(s.i, y)
        if f is None and o in ('+', '*'): f, k = s.offset(y, n), s.ceval(s.i, x)
        if f is None or k is None or abs(k) > 1 << 20: return None
        if o in ('+', '-'): return f[0], f[1]+(k if o == '+' else -k)
        k = k if o == '*' else 1 << k if 0 <= k < 16 else 0; return (f[0]*k, f[1]*k) if k > 0 else None

    # ------------------------------------------------------------ indexing
    def elem(s, e):
        """(list, address, element type) with bounds check"""
        x, ix = e.a
        if s.isdir(x):
            k = s.vkey(s.i, x.a[0]); z, ec, _, _ = s.dir[k]; q = [s.checked(e, None, y, x.a[0], d, lambda: str(z[d])) for d, y in enumerate(ix)]
            if len(q) != len(z): raise Err(f'line {e.ln}: {len(z)} indices needed')
            return None, s.dirat(k, q[0] if len(q) == 1 else s.op(f'add nsw i64 {s.op(f"mul nsw i64 {q[0]}, {z[1]}")}, {q[1]}')), ec
        b = s.ex(x); c = F(b.t); h = b.r; nm = x.a[0] if x.k == 'var' else None
        if c.k == 'X':
            i = s.checked(e, h, ix[0], nm, 0, lambda: s.hlen(h)); w = s.op(f'zext i32 {s.hdr(h, 3)} to i64'); j = s.checked(e, h, ix[1], nm, 1, lambda: w)
            return h, s.at(s.hdr(h, 0), s.op(f'add nsw i64 {s.op(f"mul nsw i64 {i}, {w}")}, {j}'), c.a[0]), c.a[0]
        for d, q in enumerate(ix):
            i = s.checked(e, h, q, nm if d == 0 else None, 0, lambda: s.hlen(h)); p = s.at(s.hdr(h, 0), i, c.a[0]); ec = c.a[0]
            if d < len(ix)-1: h = s.loadp(p, ec).r; c = F(ec)
        return h, p, ec
    def proven(s, nm, d, q): return any(k[0] == nm and k[1] == d and s.offset(q, k[2]) == k[3] for k in s.safe)
    def checked(s, e, h, q, nm, d, ln):
        if q.k == 'num' and q.a[0] < 0: n = ln(); s.guard(s.op(f'icmp uge i64 {n}, {-q.a[0]}'), e, 0); return s.op(f'sub i64 {n}, {-q.a[0]}')
        i = s.i64(s.ex(q))
        if nm is not None and s.proven(nm, d, q): return i
        s.guard(s.op(f'icmp ult i64 {i}, {ln()}'), e, 0); return i

    # ------------------------------------------------------------ output
    def show(s, es, nl):
        parts = []
        for j, x in enumerate(es):
            if j: parts.append(b' ')
            if x.k == 'fmt': parts += x.a[0]
            elif x.k == 'str': parts.append(x.a[0])
            else: parts.append((x, ''))
        if nl and len(es) == 1 and es[0].k == 'call' and s.ty(es[0]).k in ('V', None): return s.ex(es[0])
        if len(es) == 1 and es[0].k == 'call' and es[0].a[0] == 'pop' and id(es[0]) not in s.i.calls: return s.ex(es[0])
        s.write(parts+([b'\n'] if nl else []))
    def write(s, parts, vals=None):
        vals = [(p, None) if isinstance(p, bytes) else (s.ex(p[0]), p[1]) for p in parts]; buf = b''       # evaluate first, then write
        def flush():
            nonlocal buf
            if len(buf) == 1: s.call('void', 'rt_char', f'i32 {buf[0]}')
            elif buf: s.call('void', 'rt_puts', f'i64 {s.lit(buf)}')
            buf = b''
        for v, spec in vals:
            if isinstance(v, bytes): buf += v; continue
            if v.k == 'S' and not spec and v.c is not None: buf += v.c; continue
            flush(); s.fmt(v, spec)
        flush()
    def fmt(s, v, spec):
        c = F(v.t) if v.t else None
        if spec == 'q':
            if v.k == 'S': return s.call('void', 'rt_quote', f'i64 {v.r}')
            spec = ''
        if spec:
            base = 10; left = spec[0] == '<'; right = spec[0] == '>'; spec = spec.lstrip('<>^'); fill = 32
            if spec[-1:] in ('x', 'X', 'b', 'd', 'e'): base = {'x': 16, 'X': 17, 'b': 2, 'd': 10, 'e': 10}[spec[-1]]; spec = spec[:-1]
            w, _, p = spec.partition('.')
            if w[:1] == '0' and len(w) > 1: fill = 48
            w = int(w or 0)
            if v.k in 'ib' and p: v = V('f', s.conv(v, C('f')), C('f'))
            if v.k == 'f' and not p:
                if w: s.call('void', 'rt_sbegin'); s.call('void', 'rt_flt', f'double {v.r}'); return s.call('void', 'rt_strw', f'i64 {s.call("i64", "rt_send")}', f'i64 {w}', f'i32 {int(left)}')
                return s.call('void', 'rt_flt', f'double {v.r}')
            if v.k == 'f': return s.call('void', 'rt_fix', f'double {v.r}', f'i64 {int(p)}', f'i64 {w}')
            if v.k in 'ib':
                if left: s.call('void', 'rt_sbegin'); s.call('void', 'rt_num', f'i64 {s.i64(v)}'); return s.call('void', 'rt_strw', f'i64 {s.call("i64", "rt_send")}', f'i64 {w}', 'i32 1')
                return s.call('void', 'rt_numw', f'i64 {s.i64(v)}', f'i64 {w}', f'i32 {fill}', f'i32 {base}')
            if v.k == 'S': return s.call('void', 'rt_strw', f'i64 {v.r}', f'i64 {w}', f'i32 {int(not right)}')
            raise Err('format specification needs a number or string')
        if v.k in 'ib': return s.call('void', 'rt_num', f'i64 {s.i64(v)}')
        if v.k == 'f': return s.call('void', 'rt_flt', f'double {v.r}')
        if v.k == 'S': return s.call('void', 'rt_puts', f'i64 {v.r}')
        if v.k == 'T':
            for j, x in enumerate(c.a):
                if c.n and F(x).k in REF+('N', None): continue
                if j: s.call('void', 'rt_char', 'i32 32')
                s.fmt(s.val(s.op(f'extractvalue {s.lt(c)} {v.r}, {j}'), x), '')
            return
        if c.k == 'L':
            ec = F(c.a[0]); sep = 10 if ec.k == 'L' or ec.k == 'T' and not ec.n else 32
            def f(i, nx): s.sep(i, sep); s.fmt(s.loadp(s.at(s.hdr(v.r, 0), i, ec), ec), '')
            return s.forrange('0', s.hlen(v.r), '1', f)
        if c.k == 'X':
            w = s.op(f'zext i32 {s.hdr(v.r, 3)} to i64')
            def r(i, nx):
                s.sep(i, 10); s.forrange('0', w, '1', lambda j, nx: (s.sep(j, 32), s.fmt(s.loadp(s.at(s.hdr(v.r, 0), s.op(f'add i64 {s.op(f"mul i64 {i}, {w}")}, {j}'), c.a[0]), c.a[0]), '')))
            return s.forrange('0', s.hlen(v.r), '1', r)
        if c.k == 'M':
            def f(i, q): s.sep(i, 10); s.fmt(s.loadv(q, c.a[0], s.koff(c.a[0])), ''); s.call('void', 'rt_char', 'i32 32'); s.fmt(s.loadv(q, c.a[1], s.kwords(c.a[0])), '')
            return s.eachslot(v.r, c, f)
        if c.k == 'R':
            for j, (n, x) in enumerate(s.inf.fields[c.n].items()):
                if F(x).k in REF+('N', None): continue
                if j: s.call('void', 'rt_char', 'i32 32')
                s.fmt(s.loadf(s.addr(v.r, s.layout(c.n)[0][n]), x, N('fld', N('var', '?'), n)) if False else s.val(s.rawfield(v.r, c.n, n), x), '')
            return
        raise Err(f'cannot print a {show(c)}')
    def rawfield(s, h, st, n):
        c = F(s.inf.fields[st][n]); t, z, x = s.st(c); r = s.op(f'load {t}, ptr {s.addr(h, s.layout(st)[0][n])}, align {4 if c.k == "T" else z}{s.tag(f"{st}.{n}")}'); return s.op(f'{x} {t} {r} to {s.lt(c)}') if x else r
    def sep(s, i, ch): A, B = s.lab(), s.lab(); s.br(s.op(f'icmp ne i64 {i}, 0'), A, B); s.lbl(A); s.call('void', 'rt_char', f'i32 {ch}'); s.jmp(B); s.lbl(B)
    def lit(s, b):
        """packed constant string"""
        if not b: return '0'
        if b not in s.strs: n = f'@s.{len(s.strs)}'; s.strs[b] = n; s.glob.append(f'{n} = private unnamed_addr constant [{len(b)} x i8] c"'+''.join(f'\\{c:02X}' for c in b)+'", align 1')
        return f'add (i64 ptrtoint (ptr {s.strs[b]} to i64), i64 {len(b) << 35})'

    # ------------------------------------------------------------ expressions
    def ex(s, e):
        k, a = e.k, e.a
        if k == 'num': return ci(a[0]) if isinstance(a[0], int) else V('f', fl(a[0]), C('f'), a[0])
        if k == 'str': return V('S', s.lit(a[0]), C('S'), a[0])
        if k == 'nil': return V('h', '0', s.ty(e), 0)
        if k == 'var':
            n = a[0]
            if s.isvar(s.i, n): return s.getvar(n)
            return s.pseudo(e, n)
        if k == 'fmt':
            vals = [(p, None) if isinstance(p, bytes) else (s.ex(p[0]), p[1]) for p in a[0]]; s.call('void', 'rt_sbegin')
            for v, sp in vals: s.call('void', 'rt_puts', f'i64 {s.lit(v)}') if isinstance(v, bytes) else s.fmt(v, sp)
            return V('S', s.call('i64', 'rt_send'), C('S'))
        if k == 'bin':
            o = a[0]
            if o in ('and', 'or'): return s.logic(o, a[1], a[2])
            l, r = s.ex(a[1]), s.ex(a[2])
            if o == 'in': return s.contains(e, l, r)
            if o in CMPI: return s.cmp(o, l, r, e)
            return s.arith(o, l, r, a[1], a[2], e)
        if k == 'un':
            v = s.ex(a[1])
            if a[0] == 'not':
                if v.c is not None: return V('b', c=int(not v.c))
                return V('b', s.op(f'xor i1 {s.b1(v)}, true'), C('i', 1))
            if v.k == 'f': return V('f', s.op(f'fneg double {v.r}'), C('f'))
            return V('i', s.op(f'sub nsw i64 0, {s.i64(v)}') if a[0] == '-' else s.op(f'xor i64 {s.i64(v)}, -1'), C('i', 63))
        if k == 'cond':
            c = s.ex(a[0]); t = s.ty(e)
            if c.c is not None: return s.ex(a[1] if c.c else a[2])
            if s.cheap(a[1]) and s.cheap(a[2]) and t.k in ('i', 'f'):
                q = s.b1(c); x, y = s.conv(s.ex(a[1]), t), s.conv(s.ex(a[2]), t); return s.val(s.op(f'select i1 {q}, {s.lt(t)} {x}, {s.lt(t)} {y}'), t)
            p = s.slot(s.lt(t)); A, B, E = s.lab(), s.lab(), s.lab(); s.br(s.b1(c), A, B); sb = dict(s.bind)
            for l, x in ((A, a[1]), (B, a[2])): s.lbl(l); s.e(f'store {s.lt(t)} {s.conv(s.ex(x), t)}, ptr {p}'); s.merge(sb); s.jmp(E)
            s.lbl(E); return s.val(s.op(f'load {s.lt(t)}, ptr {p}'), t)
        if k == 'tup':
            t = s.ty(e); r = 'undef'; vs = [s.ex(x) for x in a[0]]
            for j, (v, c) in enumerate(zip(vs, t.a)): r = s.op(f'insertvalue {s.lt(t)} {r}, {s.lt(c)} {s.conv(v, c)}, {j}')
            return V('T', r, t)
        if k == 'lit':
            t = s.ty(e); ec = F(t.a[0]); vs = [s.ex(x) for x in a[0]]; h = s.call('i32', 'rt_list', f'i64 {len(vs)}', f'i64 {s.st(ec)[1]}')
            if vs:
                if len(vs) > 8 and all(v.c is not None and v.k in 'if' for v in vs):
                    ty = s.st(ec)[0]; n = f'@c.{len(s.glob)}'; s.glob.append(f'{n} = private unnamed_addr constant [{len(vs)} x {ty}] ['+', '.join(f'{ty} {fl(v.c) if ec.k == "f" else int(v.c)}' for v in vs)+'], align 16')
                    s.call('ptr', 'memcpy', f'ptr {s.addr(s.hdr(h, 0))}', f'ptr {n}', f'i64 {len(vs)*s.st(ec)[1]}')
                else:
                    p = s.addr(s.hdr(h, 0))
                    for j, v in enumerate(vs): s.storep(s.op(f'getelementptr i8, ptr {p}, i64 {j*s.st(ec)[1]}'), s.fresh(v, ec), ec)
            return V('h', h, t)
        if k == 'mlit':
            t = s.ty(e); ec = F(t.a[0]); z = s.st(ec)[1]; vs = [s.ex(y) for x in a[0] for y in x.a[0]]; h = s.call('i32', 'rt_matrix', f'i64 {len(a[0])}', f'i64 {len(a[0][0].a[0])}', f'i64 {z}'); p = s.addr(s.hdr(h, 0))
            for j, v in enumerate(vs): s.storep(s.op(f'getelementptr i8, ptr {p}, i64 {j*z}'), v, ec)
            return V('h', h, t)
        if k == 'map':
            t = s.ty(e); h = s.call('i32', 'rt_map', f'i32 {s.tid(t)}')
            for x, y in a[0]: key, kd, es = s.key(t, [x]); v = s.ex(y); s.storev(s.op(f'getelementptr i8, ptr @H, i64 {s.call("i64", "rt_mref", f"i32 {h}", f"i64 {key}", f"i64 {kd}", f"i64 {es}")}'), s.fresh(v, t.a[1]), t.a[1])
            return V('h', h, t)
        if k == 'typed': t = s.ty(e); return V('h', s.call('i32', 'rt_zeros', f'i64 {s.i64(s.ex(a[1]))}', f'i64 {s.st(t.a[0])[1]}'), t)
        if k == 'comp': return s.comp(e)
        if k == 'red': return s.kernel(e) or s.red(e)
        if k == 'redarr': return s.redarr(e)
        if k == 'nary':
            r = s.ex(a[1][0])
            for x in a[1][1:]: r = s.pick(a[0], r, s.ex(x)) if a[0] in ('min', 'max') else s.arith('+' if a[0] == 'sum' else '*', r, s.ex(x), None, None, e)
            return r
        if k == 'block': s.block(a[0]); return s.ex(a[1])
        if k == 'dim' and s.isdir(a[0]): return ci(s.dir[s.vkey(s.i, a[0].a[0])][0][a[1]])
        if k == 'dim':
            v = s.ex(a[0]); return V('i', s.hlen(v.r) if a[1] == 0 else s.op(f'zext i32 {s.hdr(v.r, 3)} to i64'), C('i', 32)) if F(v.t).k != 'S' else V('i', s.op(f'lshr i64 {v.r}, 35'), C('i', 32))
        if k == 'fld' and s.ty(a[0]).k == 'T':
            v = s.ex(a[0]); c = F(v.t); j = list(s.inf.fields[c.n]).index(a[1]); return s.val(s.op(f'extractvalue {s.lt(c)} {v.r}, {j}'), c.a[j])
        if k == 'fld': v = s.ex(a[0]); return s.val(s.rawfield(v.r, F(v.t).n, a[1]), s.inf.fields[F(v.t).n][a[1]])
        if k == 'slice':
            v = s.ex(a[0]); lo = s.i64(s.ex(a[1])) if a[1] is not None else '0'; hi = s.i64(s.ex(a[2])) if a[2] is not None else str((1 << 62))
            if v.k == 'S': return V('S', s.call('i64', 'rt_ssub', f'i64 {v.r}', f'i64 {lo}', f'i64 {hi}', f'i64 {e.ln}'), C('S'))
            return V('h', s.call('i32', 'rt_sub', f'i32 {v.r}', f'i64 {lo}', f'i64 {hi}', f'i64 {s.st(F(v.t).a[0])[1]}', f'i64 {e.ln}'), v.t)
        if k == 'idx':
            q = s.lastv.get((s.i.name, e.a[0].a[0])) if e.a[0].k == 'var' else None
            return s.loadp(*q) if q else s.index(e)
        if k == 'call': return s.fcall(e)
        raise Err(f'line {e.ln}: {k}')
    def cheap(s, e): return all(n.k in ('num', 'var', 'bin', 'un') and not (n.k == 'bin' and n.a[0] in ('//', '%', '/', 'in', '**') and not (n.a[2].k == 'num' and n.a[2].a[0])) for n in walk(e)) and all(s.ty(n).k in ('i', 'f') for n in walk(e) if n.k == 'var') and len(list(walk(e))) < 12
    def pseudo(s, e, n):
        c = s.ty(e)
        if n == 'arg': return V('i', s.call('i64', 'rt_arg', f'i64 {e.ln}'), c)
        if n == 'args': return V('h', s.call('i32', 'rt_args'), c)
        if n == 'input': return V('S', s.call('i64', 'rt_input'), c)
        if n == 'line': return V('S', s.call('i64', 'rt_line', f'i64 {e.ln}'), c)
        if n in ('lines', 'words'): return V('h', s.call('i32', 'rt_tokens', f'i32 {int(n == "lines")}'), c)
        if n == 'ints': return V('h', s.call('i32', 'rt_ints', f'i64 {e.ln}'), c)
        if n == 'time': return V('f', s.call('double', 'rt_time'), c)
        if n == 'inf': return V('f', '0x7FF0000000000000', c)
        if n == 'pi': return V('f', fl(3.141592653589793), c)
        raise Err(f'line {e.ln}: unknown name {n}')
    def logic(s, o, l, r):
        a = s.ex(l)
        if a.c is not None: return V('b', s.b1(s.ex(r)), C('i', 1)) if bool(a.c) == (o == 'and') else V('b', c=int(bool(a.c)))
        c = s.b1(a)
        if s.cheap(r): b = s.b1(s.ex(r)); return V('b', s.op(f'select i1 {c}, i1 {b if o == "and" else "true"}, i1 {"false" if o == "and" else b}'), C('i', 1))
        A, B = s.lab(), s.lab(); p = s.slot('i1'); s.e(f'store i1 {c}, ptr {p}'); s.br(c, *((A, B) if o == 'and' else (B, A))); s.lbl(A); sb = dict(s.bind); s.e(f'store i1 {s.b1(s.ex(r))}, ptr {p}'); s.merge(sb); s.jmp(B); s.lbl(B); return V('b', s.op(f'load i1, ptr {p}'), C('i', 1))
    def cmp(s, o, l, r, e):
        if l.k == 'T':
            res = 'true'
            if o not in ('==', '!='):                                       # lexicographic
                res = 'true' if o in ('<=', '>=') else 'false'
                for j in reversed(range(len(F(l.t).a))):
                    x, y = (s.val(s.op(f'extractvalue {s.lt(v.t)} {v.r}, {j}'), F(v.t).a[j]) for v in (l, r)); q = s.b1(s.cmp('==', x, y, e)); res = s.op(f'select i1 {q}, i1 {res}, i1 {s.b1(s.cmp(o[0], x, y, e))}')
                return V('b', res, C('i', 1))
            for j in range(len(F(l.t).a)): x, y = (s.val(s.op(f'extractvalue {s.lt(v.t)} {v.r}, {j}'), F(v.t).a[j]) for v in (l, r)); res = s.op(f'and i1 {res}, {s.b1(s.cmp("==", x, y, e))}')
            return V('b', res if o == '==' else s.op(f'xor i1 {res}, true'), C('i', 1))
        if l.k == 'S':
            if o in ('==', '!='):
                q = s.call('i1', 'rt_seq', f'i64 {l.r}', f'i64 {r.r}'); return V('b', q if o == '==' else s.op(f'xor i1 {q}, true'), C('i', 1))
            return V('b', s.op(f'icmp {CMPI[o]} i64 {s.call("i64", "rt_scmp", f"i64 {l.r}", f"i64 {r.r}")}, 0'), C('i', 1))
        if l.k == 'h' or r.k == 'h': return V('b', s.op(f'icmp {CMPI[o]} i32 {l.r}, {r.r}'), C('i', 1))
        if 'f' in (l.k, r.k): f = C('f'); return V('b', s.op(f'fcmp {CMPF[o]} double {s.conv(l, f)}, {s.conv(r, f)}'), C('i', 1))
        return V('b', s.op(f'icmp {CMPI[o]} i64 {s.i64(l)}, {s.i64(r)}'), C('i', 1))
    def arith(s, o, l, r, le, re, e, fast=''):
        if l.k == 'S' and o == '+': return V('S', s.call('i64', 'rt_cat', f'i64 {l.r}', f'i64 {r.r}'), C('S'))
        if l.k == 'S' and o == '*': return V('S', s.call('i64', 'rt_srep', f'i64 {l.r}', f'i64 {s.i64(r)}'), C('S'))
        if l.k == 'h' and o == '+': return V('h', s.call('i32', 'rt_cat2', f'i32 {l.r}', f'i32 {r.r}', f'i64 {s.st(F(l.t).a[0])[1]}'), l.t)
        if l.k == 'h' and o == '*': return V('h', s.call('i32', 'rt_rep', f'i32 {l.r}', f'i64 {s.i64(r)}', f'i64 {s.st(F(l.t).a[0])[1]}'), l.t)
        if l.c is not None and r.c is not None and l.k in 'ib' and r.k in 'ib' and o not in ('/', '**') and not (o in ('//', '%') and r.c == 0):
            x, y = int(l.c), int(r.c)
            if o != '>>>' and (o not in ('<<', '>>') or 0 <= y < 64): v = {'+': lambda: x+y, '-': lambda: x-y, '*': lambda: x*y, '//': lambda: x//y, '%': lambda: x % y, '&': lambda: x & y, '|': lambda: x | y, '^': lambda: x ^ y, '<<': lambda: x << y, '>>': lambda: x >> y}[o](); return ci((v+(1 << 63)) % (1 << 64)-(1 << 63))
        if o == '**':
            if r.c is not None and l.k == 'f' or r.c is not None and r.c == .5:
                if r.c == .5: return V('f', s.call('double', 'llvm.sqrt.f64', f'double {s.conv(l, C("f"))}'), C('f'))
                if isinstance(r.c, int) and 1 <= abs(r.c) <= 8:
                    q = l.r
                    for _ in range(abs(r.c)-1): q = s.op(f'fmul double {q}, {l.r}')
                    return V('f', q if r.c > 0 else s.op(f'fdiv double {fl(1)}, {q}'), C('f'))
            if 'f' in (l.k, r.k) or r.c is not None and r.c < 0: return V('f', s.call('double', 'rt_pow', f'double {s.conv(l, C("f"))}', f'double {s.conv(r, C("f"))}'), C('f'))
            if r.c is not None and 1 <= r.c <= 4:
                q = s.i64(l)
                for _ in range(r.c-1): q = s.op(f'mul i64 {q}, {s.i64(l)}')
                return V('i', q, C('i', 63))
            if l.c == 2: return V('i', s.op(f'shl i64 1, {s.i64(r)}'), C('i', 63))
            return V('i', s.call('i64', 'rt_ipow', f'i64 {s.i64(l)}', f'i64 {s.i64(r)}', f'i64 {e.ln}'), C('i', 63))
        if o == '/' or 'f' in (l.k, r.k):
            f = C('f'); x, y = s.conv(l, f), s.conv(r, f)
            if o in ('+', '-', '*', '/'): return V('f', s.op(f'{dict(zip("+-*/", ("fadd", "fsub", "fmul", "fdiv")))[o]} {fast or ("contract" if o == "*" and s.insum else "")} double {x}, {y}'), f)
            q = s.call('double', 'llvm.floor.f64', f'double {s.op(f"fdiv double {x}, {y}")}')
            return V('f', q, f) if o == '//' else V('f', s.op(f'fsub double {x}, {s.op(f"fmul double {q}, {y}")}'), f)
        x, y = s.i64(l), s.i64(r); I = C('i', 63)
        if o in ('+', '-', '*', '&', '|', '^'): return V('i', s.op(f'{dict(zip("+-*&|^", ("add", "sub", "mul", "and", "or", "xor")))[o]} i64 {x}, {y}'), I)
        if o in ('<<', '>>', '>>>'):
            if r.c is None and not (re is not None and s.nat(re) and s.ty(re).b <= 6): y = s.op(f'and i64 {y}, 63')
            return V('i', s.op(f'{"shl" if o == "<<" else "ashr" if o == ">>" else "lshr"} i64 {x}, {y}'), I)
        # // and % round down; natural operands use plain unsigned division
        nl = l.c is not None and l.c >= 0 or le is not None and s.nat(le); nr = r.c is not None and r.c > 0 or re is not None and s.nat(re)
        if r.c is None: s.guard(s.op(f'icmp ne i64 {y}, 0'), e, 2)
        elif r.c == 0: raise Err(f'line {e.ln}: division by zero')
        if r.c is not None and r.c > 0 and r.c & (r.c-1) == 0: return V('i', s.op(f'ashr i64 {x}, {r.c.bit_length()-1}') if o == '//' else s.op(f'and i64 {x}, {r.c-1}'), I)
        if nl and nr:
            w = lambda v, q: v.c is not None and v.c < 1 << 32 or q is not None and s.ty(q).k == 'i' and s.ty(q).b <= 32
            if w(l, le) and w(r, re): return V('i', s.op(f'zext i32 {s.op(f"{"udiv" if o == "//" else "urem"} i32 {s.op(f"trunc i64 {x} to i32")}, {s.op(f"trunc i64 {y} to i32")}")} to i64'), I)
            return V('i', s.op(f'{"udiv" if o == "//" else "urem"} i64 {x}, {y}'), I)
        m = s.op(f'srem i64 {x}, {y}')
        if r.c is not None and r.c > 0 or nr: adj = s.op(f'icmp slt i64 {m}, 0')
        else: adj = s.op(f'and i1 {s.op(f"icmp ne i64 {m}, 0")}, {s.op(f"icmp slt i64 {s.op(f"xor i64 {m}, {y}")}, 0")}')
        if o == '%': return V('i', s.op(f'add i64 {m}, {s.op(f"select i1 {adj}, i64 {y}, i64 0")}'), I)
        return V('i', s.op(f'add i64 {s.op(f"sdiv i64 {x}, {y}")}, {s.op(f"sext i1 {adj} to i64")}'), I)
    insum = False
    def pick(s, k, a, b):
        if a.k == 'S': c = s.op(f'icmp {"sgt" if k == "max" else "slt"} i64 {s.call("i64", "rt_scmp", f"i64 {a.r}", f"i64 {b.r}")}, 0'); return V('S', s.op(f'select i1 {c}, i64 {a.r}, i64 {b.r}'), C('S'))
        if 'f' in (a.k, b.k): f = C('f'); x, y = s.conv(a, f), s.conv(b, f); c = s.op(f'fcmp nnan nsz {"ogt" if k == "max" else "olt"} double {x}, {y}'); return V('f', s.op(f'select nnan nsz i1 {c}, double {x}, double {y}'), f)
        return V('i', s.call('i64', f'llvm.s{k}.i64', f'i64 {s.i64(a)}', f'i64 {s.i64(b)}'), C('i', 63))
    def contains(s, e, l, r):
        c = F(r.t)
        if c.k == 'M':
            if F(c.a[0]).k == 'T': k, kd, es = s.key(c, [e.a[1]])
            else: k, kd, es = s.conv(l, C('i')) if l.k != 'f' else s.op(f'bitcast double {l.r} to i64'), int(l.k == 'S'), s.kwords(c.a[0])+s.words(c.a[1])
            return V('b', s.call('i1', 'rt_mhas', f'i32 {r.r}', f'i64 {k}', f'i64 {kd}', f'i64 {es}'), C('i', 1))
        if c.k == 'S':
            t = r.c if isinstance(r.c, (str, bytes)) else None; t = t.encode('utf-8', 'surrogateescape') if isinstance(t, str) else t
            if t and l.k == 'i' and max(t)-min(t) < 64:                          # one byte out of a constant set: bit test
                x = s.op(f'sub i64 {s.i64(l)}, {min(t)}'); m = sum(1 << b-min(t) for b in set(t)); m -= (m >> 63) << 64; q = s.op(f'lshr i64 {m}, {s.op(f"and i64 {x}, 63")}'); return V('b', s.op(f'and i1 {s.op(f"icmp ult i64 {x}, 64")}, {s.op(f"trunc i64 {q} to i1")}'), C('i', 1))
            if l.k in 'ib': l = V('S', s.call('i64', 'rt_chr', f'i64 {s.i64(l)}'), C('S'))
            return V('b', s.op(f'icmp sge i64 {s.call("i64", "rt_find", f"i64 {r.r}", f"i64 {l.r}", "i64 0")}, 0'), C('i', 1))
        ec = F(c.a[0]); p = s.slot('i1'); s.e(f'store i1 false, ptr {p}'); E = s.lab()
        def f(i, nx): q = s.cmp('==', s.loadp(s.at(s.hdr(r.r, 0), i, ec), ec), l, e); A = s.lab(); s.br(s.b1(q), A, nx); s.lbl(A); s.e(f'store i1 true, ptr {p}'); s.jmp(E); s.dead()
        s.forrange('0', s.hlen(r.r), '1', f); s.jmp(E); s.lbl(E); return V('b', s.op(f'load i1, ptr {p}'), C('i', 1))
    def index(s, e):
        x, ix = e.a; c = s.ty(x)
        if c.k == 'M':
            h = s.ex(x); k, kd, es = s.key(c, ix); return s.some(s.loadv(s.op(f'getelementptr i8, ptr @H, i64 {s.call("i64", "rt_mget", f"i32 {h.r}", f"i64 {k}", f"i64 {kd}", f"i64 {es}")}'), c.a[1]))
        if c.k == 'T': v = s.ex(x); j = ix[0].a[0] % len(c.a); return s.val(s.op(f'extractvalue {s.lt(c)} {v.r}, {j}'), c.a[j])
        if c.k == 'S': return s.char(e, s.ex(x), ix[0])
        if c.k == 'L' and len(ix) > 1 and s.leafstr(c, len(ix)): v = s.index(N('idx', x, ix[:-1], ln=e.ln)); return s.char(e, v, ix[-1])
        h, p, ec = s.elem(e); return s.loadp(p, ec)
    def some(s, v):
        """a missing list or map reads as an empty one"""
        if v.k == 'h' and F(v.t).k in ('L', 'M', 'X'): s.decl['@rt_empty'] = '@rt_empty = external constant [4 x i32]'; return V('h', s.op(f'select i1 {s.op(f"icmp eq i32 {v.r}, 0")}, i32 {s.op(f"trunc i64 {s.op("lshr i64 ptrtoint (ptr @rt_empty to i64), 3")} to i32")}, i32 {v.r}'), v.t)
        return v
    def grown(s, x):
        """container x about to be modified; a missing list or map inside a map is created on the way"""
        if x.k == 'idx' and s.ty(x.a[0]).k == 'M' and s.ty(x).k in ('L', 'M'):
            h, p, c = s.place(x); r = s.loadv(p, c).r; q = s.slot('i32'); s.e(f'store i32 {r}, ptr {q}'); A, B = s.lab(), s.lab(); s.br(s.op(f'icmp eq i32 {r}, 0'), A, B); s.lbl(A)
            n = V('h', s.call('i32', 'rt_map', f'i32 {s.tid(c)}') if F(c).k == 'M' else s.call('i32', 'rt_list', 'i64 0', f'i64 {s.st(F(c).a[0])[1]}'), c); s.into(h, n, c, s.owner(x)); s.storev(p, n, c); s.e(f'store i32 {n.r}, ptr {q}'); s.jmp(B); s.lbl(B); return V('h', s.op(f'load i32, ptr {q}'), c)
        return s.ex(x)
    def leafstr(s, c, n):
        for _ in range(n-1): c = F(c.a[0])
        return c.k == 'S'
    def char(s, e, v, q):
        n = s.op(f'lshr i64 {v.r}, 35')
        if q.k == 'num' and q.a[0] < 0: i = s.op(f'add i64 {n}, {q.a[0]}')
        else: i = s.i64(s.ex(q))
        if not (e.a[0].k == 'var' and s.proven(e.a[0].a[0], 0, q)): s.guard(s.op(f'icmp ult i64 {i}, {n}'), e, 0)
        p = s.op(f'getelementptr i8, ptr @H, i64 {s.op(f"add i64 {s.op(f"and i64 {v.r}, 34359738367")}, {i}")}'); return V('i', s.op(f'zext i8 {s.op(f"load i8, ptr {p}, align 1{s.tag("chr")}")} to i64'), C('i', 8))

    # ------------------------------------------------------------ quantifiers
    def bodyx(s, b):
        """value of a quantifier body"""
        if b.k == 'block': s.block(b.a[0]); return s.ex(b.a[1])
        return s.ex(b)
    def par(s):
        """loop metadata: vectorise freely"""
        return ''
    def red(s, e):
        k, gs, b = e.a; t = s.ty(e)
        if k == 'sort': return s.sortq(e)
        if k in ('sum', 'count', 'prod', 'min', 'max') and s.ty(b).k in ('i', 'f') and not s.o.small and not s.nokern and not any(n.k in ('set', 'aug', 'while', 'for') for n in walk(b)):
            it = s.nest(gs, None, 16)
            if it and len(it)*sum(1 for _ in walk(b)) <= 400 and not any(n.k in ('red', 'comp') and not s.nested(n, set(it[0])) for n in walk(b)):
                sb = dict(s.bind); r = None; si, s.insum = s.insum, k == 'sum'
                for ix in it:
                    s.bind.update({n: ci(v) for n, v in ix.items()}); v = s.ex(b)
                    if k == 'count': v = V('i', s.i64(V('b', s.b1(v), C('i', 1), v.c)), C('i', 1), None if v.c is None else int(bool(v.c)))
                    r = v if r is None else s.pick(k, r, v) if k in ('min', 'max') else s.arith('*' if k == 'prod' else '+', r, v, None, None, e, FAST if 'f' in (r.k, v.k) else '')
                s.bind = sb; s.insum = si; return r if t.k != 'f' or r.k == 'f' else V('f', s.conv(r, C('f')), C('f'))
        s.unbind(b); r = s.enter(e, [N('expr', [b])]); arg = k.startswith('arg'); mm = 'max' if 'max' in k else 'min'; E = s.lab(); bt = s.ty(b)
        if k in ('any', 'all'):
            p = s.slot('i1'); s.e(f'store i1 {"false" if k == "any" else "true"}, ptr {p}')
            def f(nx): c = s.b1(s.bodyx(b)); A = s.lab(); s.br(c, *((A, nx) if k == 'any' else (nx, A))); s.lbl(A); s.e(f'store i1 {"true" if k == "any" else "false"}, ptr {p}'); s.jmp(E); s.dead()
            s.gens(gs, f, b, r); s.jmp(E); s.lbl(E); s.leave(r); return V('b', s.op(f'load i1, ptr {p}'), C('i', 1))
        isf = bt.k == 'f'; ct = C('f') if isf else C('i', 63) if bt.k != 'S' else C('S'); T = s.lt(ct); p = s.slot(T); si = s.insum; s.insum = k == 'sum'
        if k in ('sum', 'count'): z = fl(0.0) if isf and k == 'sum' else '0'; T = 'i64' if k == 'count' else T; p = s.slot(T) if k == 'count' else p
        elif k == 'prod': z = fl(1) if isf else '1'
        elif bt.k == 'S': z = '0'
        else: z = ('0xFFF0000000000000' if mm == 'max' else '0x7FF0000000000000') if isf else str(-(1 << 63) if mm == 'max' else (1 << 63)-1)
        small = 16 if bt.b <= 8 else 32 if bt.b <= 16 else 0       # running minimum or maximum of narrow values: narrow registers, more of them at once
        if k in ('min', 'max') and bt.k == 'i' and small and not s.o.small:
            T = f'i{small}'; z = '-1' if k == 'max' else str((1 << small-1)-1); p = s.slot(T); s.e(f'store {T} {z}, ptr {p}')
            def f(nx): v = s.op(f'trunc i64 {s.i64(s.bodyx(b))} to {T}'); s.e(f'store {T} {s.call(T, f"llvm.s{k}.{T}", f"{T} {s.op(f"load {T}, ptr {p}")}", f"{T} {v}")}, ptr {p}')
            s.gens(gs, f, b, r); s.leave(r); s.insum = si; v = s.op(f'load {T}, ptr {p}'); s.guard(s.op(f'icmp ne {T} {v}, {z}'), e, 4); return s.val(s.op(f'sext {T} {v} to i64'), t)
        s.e(f'store {T} {z}, ptr {p}'); has = s.slot('i1') if arg or bt.k == 'S' and k in ('min', 'max') else None
        if has: s.e(f'store i1 false, ptr {has}')
        if arg: g = next(x for x in gs if x.k != 'if'); gv = g.a[0] if g.k == 'rng' else g.a[0][0]; gc = s.vcell(gv); bp = s.slot(s.lt(gc)); s.e(f'store {s.lt(gc)} {s.zero(gc)}, ptr {bp}')
        def f(nx):
            v = s.bodyx(b)
            if k == 'count': v = V('b', s.b1(v), C('i', 1)); s.e(f'store i64 {s.op(f"add i64 {s.op(f"load i64, ptr {p}")}, {s.i64(v)}")}, ptr {p}'); return
            o = s.val(s.op(f'load {T}, ptr {p}'), ct)
            if k in ('sum', 'prod'): s.e(f'store {T} {s.conv(s.arith("+" if k == "sum" else "*", o, v, None, None, e, FAST if isf else ""), ct)}, ptr {p}'); return
            if arg or bt.k == 'S':
                h = s.op(f'load i1, ptr {has}'); c = s.op(f'or i1 {s.b1(s.cmp(">" if mm == "max" else "<", v, o, e))}, {s.op(f"xor i1 {h}, true")}'); A = s.lab(); s.br(c, A, nx); s.lbl(A); s.e(f'store i1 true, ptr {has}'); s.e(f'store {T} {s.conv(v, ct)}, ptr {p}')
                if arg: s.e(f'store {s.lt(gc)} {s.conv(s.outq(s.getvar(gv) if gv in s.bind else s.val(s.op(f"load {s.lt(gc)}, ptr {s.varp(gv)}"), gc), gc, r), gc)}, ptr {bp}')
                return
            s.e(f'store {T} {s.conv(s.pick(mm, o, v), ct)}, ptr {p}')
        s.gens(gs, f, b, r); s.leave(r); s.insum = si; v = s.op(f'load {T}, ptr {p}')
        if has: s.guard(s.op(f'load i1, ptr {has}'), e, 4)
        elif k in ('min', 'max'): s.guard(s.op(f'fcmp une double {v}, {z}') if isf else s.op(f'icmp ne i64 {v}, {z}'), e, 4)
        if arg: return s.val(s.op(f'load {s.lt(gc)}, ptr {bp}'), gc)
        return V('i', v, C('i', 62)) if k == 'count' else s.val(v, ct)
    def outq(s, v, c, r): return v if r is None else s.survive(v, c, lambda: s.op(f'add i64 {s.op(f"load i64, ptr {r[2][1]}")}, -8'))
    def redarr(s, e):
        k, x = e.a; n = f'e.{id(e)}'
        c = s.ty(x)
        if k in ('argmax', 'argmin'):
            i = f'i.{id(e)}'; s.i.vars[i] = C('i', 32); s.i.vars[n] = C('i', 8) if c.k == 'S' else F(c.a[0]); q = N('red', k, [N('each', [i, n], x, ln=e.ln)], N('var', n), ln=e.ln); s.i.ty[id(q.a[2])] = F(s.i.vars[n]); s.i.ty[id(q)] = C('i', 32)
            s.keepalive = getattr(s, 'keepalive', []); s.keepalive.append(q); return s.red(q)
        s.i.vars[n] = C('i', 8) if c.k == 'S' else F(c.a[0]); v = N('var', n, ln=e.ln); q = N('red', k, [N('each', [n], x, ln=e.ln)], v, ln=e.ln); s.i.ty[id(v)] = F(s.i.vars[n]); s.i.ty[id(q)] = s.ty(e); s.keepalive = getattr(s, 'keepalive', []); s.keepalive.append(q); return s.red(q)
    def lastonly(s, e):
        """a table of which only the last element is read afterwards need not be stored: rolling row or wavefront"""
        v = e.rec; t = s.ty(e); b = s.i.f['body']; refs = [n for n in walk(b) if n.k == 'var' and n.a[0] == v]; own = {id(n) for n in walk(e) if n.k == 'var' and n.a[0] == v}
        if t.k != 'X' or v in s.inf.shared or id(refs[0]) in own: return False
        last = {id(n.a[0]): n for n in walk(b) if n.k == 'idx' and n.a[0].k == 'var' and n.a[0].a[0] == v and len(n.a[1]) == 2 and all(x.k == 'num' and x.a[0] == -1 for x in n.a[1])}
        if any(id(n) not in own and id(n) not in last for n in refs[1:]): return False
        s.lastuse = next(iter(last.values()), e); r = kernel(s, e, rec=v)
        if r is None: return False
        c = F(t.a[0]); p = s.slot(s.st(c)[0]); s.storep(p, r, c); s.lastv[s.i.name, v] = p, c; return True
    def rectable(s, e): h = s.comp(e); s.guard(s.op(f'icmp ne i64 {s.op(f"mul i64 {s.hlen(h.r)}, {s.op(f"zext i32 {s.hdr(h.r, 3)} to i64")}")}, 0'), s.lastuse, 0); L = s.op(f'sub i64 {s.hlen(h.r)}, 1'); w = s.op(f'zext i32 {s.hdr(h.r, 3)} to i64'); c = F(s.ty(e).a[0]); return s.loadp(s.at(s.hdr(h.r, 0), s.op(f'sub i64 {s.op(f"mul i64 {s.hlen(h.r)}, {w}")}, 1'), c), c)
    lastv = None
    def bindrec(s, e, h):
        """the table is visible under its name before it is filled; elements not filled yet read as zero"""
        if e.rec: s.call('void', 'rt_clear0', f'i32 {h}', f'i64 {s.st(F(s.ty(e).a[0]))[1]}'); s.setvar(e.rec, V('h', h, s.ty(e)))
    def comp(s, e):
        gs, b = e.a; t = s.ty(e); ec = F(t.a[0]); z = s.st(ec)[1]
        if (t.k == 'X' or len(gs) == 1) and any(g.k == 'rng' and not all(s.pure(x) for x in (g.a[1], g.a[2])) for g in gs):      # bounds with side effects: evaluated once, used for size and loop
            q = []
            for g in gs:
                ab = []
                for x in g.a[1:3]:
                    if s.pure(x): ab.append(x); continue
                    y = N('var', f'bnd.{id(x)}', ln=g.ln); s.i.vars[y.a[0]] = s.i.ty[id(y)] = s.ty(x); s.bind[y.a[0]] = s.ex(x); ab.append(y)
                q.append(N('rng', g.a[0], *ab, *g.a[3:], ln=g.ln))
            e2 = N('comp', q, b, ln=e.ln); e2.rec = e.rec; s.i.ty[id(e2)] = t; s.keepalive = getattr(s, 'keepalive', []); s.keepalive.append(e2); return s.comp(e2)
        s.unbind(b)
        if t.k == 'X':
            ns = []
            for g in gs: L = s.i64(s.ex(g.a[1])); H = s.bound(g.a[2], g.a[4]); ns.append(s.op(f'sub i64 {H}, {L}'))
            h = s.call('i32', 'rt_matrix', f'i64 {ns[0]}', f'i64 {ns[1]}', f'i64 {z}'); w = s.op(f'zext i32 {s.hdr(h, 3)} to i64'); d = s.hdr(h, 0); ix = []; s.bindrec(e, h)
            if not e.rec and s.kernel(e, h): return V('h', h, t)
            r = s.enter(e, [N('expr', [b])]); s.gens(gs, lambda nx: s.storep(s.at(d, s.op(f'add i64 {s.op(f"mul i64 {ix[0]}, {w}")}, {ix[1]}'), ec), s.into(h, s.bodyx(b), ec, t), ec), b, r, ix); s.leave(r); return V('h', h, t)
        g = gs[0]
        if len(gs) == 1 and (g.k == 'rng' and g.a[3] is None or g.k == 'each' and s.ty(g.a[1]).k in ('L', 'S') and not (g.a[1].k == 'var' and not s.isvar(s.i, g.a[1].a[0]))):      # length known in advance
            if g.k == 'rng': L = s.i64(s.ex(g.a[1])); H = s.bound(g.a[2], g.a[4]); n = s.call('i64', 'llvm.smax.i64', f'i64 {s.op(f"sub i64 {H}, {L}")}', 'i64 0')
            elif s.isdir(g.a[1]): dz = s.dir[s.vkey(s.i, g.a[1].a[0])][0]; n = str(dz[0]*(dz+(1,))[1])
            else:
                v = s.ex(g.a[1])
                if g.a[1].k != 'var':                             # evaluated once: the loop runs over the value just computed
                    t0 = s.ty(g.a[1]); x0 = N('var', f'src.{id(e)}', ln=g.ln); s.i.vars[x0.a[0]] = t0; s.i.ty[id(x0)] = t0; s.bind[x0.a[0]] = v; gs = [N('each', g.a[0], x0, ln=g.ln)]; s.keepalive = getattr(s, 'keepalive', []); s.keepalive.append(gs)
                    if v.k == 'h' and s.stable(t0): s.viewof[v.r] = s.look(v.r, t0)
                n = s.hlen(v.r) if v.k == 'h' else s.op(f'lshr i64 {v.r}, 35')
            h = s.call('i32', 'rt_list', f'i64 {n}', f'i64 {z}'); ix = []; s.bindrec(e, h)
            if not e.rec and s.kernel(e, h): return V('h', h, t)
            if g.k == 'each':                                     # index comes from a counter
                p = s.slot('i64'); s.e(f'store i64 0, ptr {p}'); d = s.hdr(h, 0); r = s.enter(e, [N('expr', [b])])
                def f(nx): i = s.op(f'load i64, ptr {p}'); s.storep(s.at(d, i, ec), s.into(h, s.bodyx(b), ec, t), ec); s.e(f'store i64 {s.op(f"add nuw nsw i64 {i}, 1")}, ptr {p}')
                s.gens(gs, f, b, r); s.leave(r); return V('h', h, t)
            d = s.hdr(h, 0); r = s.enter(e, [N('expr', [b])]); s.gens(gs, lambda nx: s.storep(s.at(d, ix[0], ec), s.into(h, s.bodyx(b), ec, t), ec), b, r, ix); s.leave(r); return V('h', h, t)
        h = s.call('i32', 'rt_list', 'i64 0', f'i64 {z}'); s.bindrec(e, h); r = s.enter(e, [N('expr', [b])]); s.gens(gs, lambda nx: s.push(h, s.bodyx(b), t), b, r); s.leave(r); return V('h', h, t)
    def pure(s, e):
        """can be evaluated twice: no user function, no reading, nothing taken away"""
        return not any(n.k in ('block', 'set', 'aug') or n.k == 'call' and (id(n) in s.i.calls or n.a[0] in ('pop', 'read', 'put', 'run', 'env', 'has', 'drop', 'warn', 'exepath')) or n.k == 'var' and n.a[0] in ('line', 'lines', 'words', 'ints', 'input', 'time') and not s.isvar(s.i, n.a[0]) for n in walk(e))
    nokern = 0
    def reaches(s, i, goal):
        seen, todo = set(), list(i.calls.values())
        while todo:
            x = todo.pop()
            if x is goal: return True
            if id(x) not in seen: seen.add(id(x)); todo += x.calls.values()
        return False
    def kernel(s, e, into=None, ptr=None):
        """try the lane engine.  For arrays: when an index check fails at run time the ordinary code runs instead"""
        r = kernel(s, e, into, ptr)
        if r == 'tiled':                                          # small sizes: the same without blocking
            E = s.fallback; nt, s.notile = s.notile, True; r = kernel(s, e, into, ptr); s.notile = nt
            if r is True: s.jmp(E); s.lbl(E); return True
            if r == 'both': E2 = s.fallback; s.plain(e, into, ptr, E2); s.jmp(E); s.lbl(E); return True
            s.fallback = E; r = 'both'
        if r == 'both': s.plain(e, into, ptr, s.fallback); return True
        return r
    notile = False
    def plain(s, e, into, ptr, E):
        """the array expression without the lane engine"""
        s.nokern += 1; t = s.ty(e); ec = F(t.a[0]); ix = []; gs, b = e.a
        if ptr: at = lambda: s.op(f'getelementptr {s.st(ec)[0]}, ptr {ptr}, i64 {ix[0] if len(gs) == 1 else s.op(f"add i64 {s.op(f"mul i64 {ix[0]}, {s.dirdims[1]}")}, {ix[1]}")}')
        else: d = s.hdr(into, 0); w = s.op(f'zext i32 {s.hdr(into, 3)} to i64'); at = lambda: s.at(d, ix[0] if len(gs) == 1 else s.op(f'add i64 {s.op(f"mul i64 {ix[0]}, {w}")}, {ix[1]}'), ec)
        s.gens(gs, lambda nx: s.storep(at(), s.bodyx(b), ec), b, None, ix); s.jmp(E); s.lbl(E); s.nokern -= 1
    def order(s, v, c):
        """64 bit word that sorts like v; kind 1 = string compared at the end"""
        c = F(c)
        if c.k == 'S': return v.r, 1
        if c.k == 'f': b = s.op(f'bitcast double {s.conv(v, c)} to i64'); m = s.op(f'ashr i64 {b}, 63'); return s.op(f'xor i64 {b}, {s.op(f"or i64 {m}, -9223372036854775808")}'), 0
        return s.op(f'xor i64 {s.conv(v, C("i"))}, -9223372036854775808'), 0
    def sortq(s, e):
        """sort gens: key   ->  list of the first generator's elements ordered by key; tuples compare component by component"""
        _, gs, b = e.a; t = s.ty(e); ec = F(t.a[0]); g = next(x for x in gs if x.k != 'if'); gv = g.a[0] if g.k == 'rng' else g.a[0][0]; kc = s.ty(b); s.unbind(b)
        ks = [F(x) for x in kc.a] if kc.k == 'T' else [kc]; W = C('i', 63); wl = C('L', a=[W]); tmp = s.call('i32', 'rt_list', 'i64 0', f'i64 {s.st(ec)[1]}'); kl = [s.call('i32', 'rt_list', 'i64 0', 'i64 8') for _ in ks]
        def f(nx):
            x = s.getvar(gv) if gv in s.bind else s.val(s.op(f'load {s.lt(s.vcell(gv))}, ptr {s.varp(gv)}'), s.vcell(gv)); v = s.bodyx(b); s.push(tmp, x, t)
            for j, (h, c) in enumerate(zip(kl, ks)): q = v if kc.k != 'T' else s.val(s.op(f'extractvalue {s.lt(kc)} {v.r}, {j}'), c); s.push(h, V('i', s.order(q, c)[0], W), wl)
        s.gens(gs, f, b); n = s.hlen(tmp); return s.permuted(tmp, [(s.addr(s.hdr(h, 0)), int(c.k == 'S')) for h, c in zip(kl, ks)], n, t)
    def permuted(s, h, keys, n, t):
        ec = F(t.a[0]); z = s.st(ec)[1]; pm = s.call('i32', 'rt_list', f'i64 {n}', 'i64 4'); pc = C('i', 32); s.forrange('0', n, '1', lambda i, nx: s.storep(s.at(s.hdr(pm, 0), i, pc), V('i', i, pc), pc))
        if len(keys) == 1: s.call('void', 'rt_sortby', f'i64 {s.op(f"ptrtoint ptr {keys[0][0]} to i64")}', f'i32 {pm}', f'i64 {n}', f'i64 {keys[0][1]}')
        else:
            q = s.slot(f'[{len(keys)} x i64]')
            for j, (p, kd) in enumerate(keys): s.e(f'store i64 {s.op(f"ptrtoint ptr {p} to i64")}, ptr {s.op(f"getelementptr i64, ptr {q}, i64 {j}")}')
            s.call('void', 'rt_sortkeys', f'i64 {s.op(f"ptrtoint ptr {q} to i64")}', f'i32 {pm}', f'i64 {n}', f'i64 {len(keys)}', f'i64 {sum(int(kd == 1) << j for j, (p, kd) in enumerate(keys))}')
        o = s.call('i32', 'rt_list', f'i64 {n}', f'i64 {z}'); s.forrange('0', n, '1', lambda i, nx: s.storep(s.at(s.hdr(o, 0), i, ec), s.loadp(s.at(s.hdr(h, 0), s.loadp(s.at(s.hdr(pm, 0), i, pc), pc).r, ec), ec), ec)); return V('h', o, t)
    def sortlist(s, v, e, x=None):
        t = F(v.t); ec = F(t.a[0]); z = s.st(ec)[1]
        if ec.k in ('i', 'f', 'S') and not (ec.k == 'f' and z == 4):
            own = x is not None and (x.k in ('comp', 'lit', 'slice', 'typed') or x.k == 'bin' or x.k == 'var' and not s.isvar(s.i, x.a[0]) or x.k == 'call' and id(x) not in s.i.calls and x.a[0] not in s.inf.fields and x.a[0] not in ('pop', 'get'))       # a temporary is sorted in place
            h = v.r if own else s.call('i32', 'rt_sub', f'i32 {v.r}', 'i64 0', f'i64 {1 << 62}', f'i64 {z}', 'i64 0'); s.call('void', 'rt_sort', f'i32 {h}', f'i64 {1 if ec.k == "S" else 2 if ec.k == "f" else 3 if ec.fix == "i32" else 0}', f'i64 {z}'); return V('h', h, t)
        if ec.k != 'T': raise Err(f'line {e.ln}: cannot sort a {show(t)}; use  sort x in a: key')
        n = s.hlen(v.r); W = C('i', 63); keys = []
        for j, c in enumerate(ec.a):
            k = s.call('i32', 'rt_list', f'i64 {n}', 'i64 8'); s.forrange('0', n, '1', lambda i, nx: s.storep(s.at(s.hdr(k, 0), i, W), V('i', s.order(s.val(s.op(f'extractvalue {s.lt(ec)} {s.loadp(s.at(s.hdr(v.r, 0), i, ec), ec).r}, {j}'), c), c)[0], W), W)); keys.append((s.addr(s.hdr(k, 0)), int(F(c).k == 'S')))
        return s.permuted(v.r, keys, n, t)

    # ------------------------------------------------------------ calls
    def joined(s, x, sep):
        """[..].join(sep) written straight into the new string, when producing the pieces neither allocates nor prints"""
        gs, b = x.a; i = s.i; calm = lambda q: not s.allocs(i, q) and all(i.calls[id(n)].quiet for n in walk(q) if n.k == 'call' and id(n) in i.calls) and not any(n.k == 'var' and n.a[0] in ('lines', 'words', 'ints', 'line', 'input') and not s.isvar(i, n.a[0]) or n.k in ('block', 'red') for n in walk(q))
        def can(q):
            if q.k == 'str': return True
            if q.k == 'fmt': return all(isinstance(p, bytes) or calm(p[0]) and s.ty(p[0]).k in ('i', 'f', 'S') for p in q.a[0])
            if q.k == 'cond': return calm(q.a[0]) and can(q.a[1]) and can(q.a[2])
            if q.k == 'call' and id(q) not in i.calls and q.a[0] in ('chr', 'str'): return calm(q.a[1][0]) and s.ty(q.a[1][0]).k in ('i', 'f', 'S')
            return s.ty(q).k == 'S' and calm(q)
        if x.rec or not all(calm(g) for g in gs) or not can(b): return None
        def out(q):
            if q.k == 'str': s.call('void', 'rt_puts', f'i64 {s.lit(q.a[0])}')
            elif q.k == 'fmt':
                for p in q.a[0]: s.call('void', 'rt_puts', f'i64 {s.lit(p)}') if isinstance(p, bytes) else s.fmt(s.ex(p[0]), p[1])
            elif q.k == 'cond':
                A, B, E = s.lab(), s.lab(), s.lab(); s.br(s.b1(s.ex(q.a[0])), A, B); s.lbl(A); out(q.a[1]); s.jmp(E); s.lbl(B); out(q.a[2]); s.jmp(E); s.lbl(E)
            elif q.k == 'call' and id(q) not in i.calls and q.a[0] == 'chr': s.call('void', 'rt_char', f'i32 {s.op(f"trunc i64 {s.i64(s.ex(q.a[1][0]))} to i32")}')
            elif q.k == 'call' and id(q) not in i.calls and q.a[0] == 'str': s.fmt(s.ex(q.a[1][0]), '')
            else: s.call('void', 'rt_puts', f'i64 {s.ex(q).r}')
        t = s.ex(sep); first = None
        if t.c not in ('', b''): first = s.slot('i1'); s.e(f'store i1 true, ptr {first}')
        s.unbind(b); s.call('void', 'rt_sbegin')
        def f(nx):
            if first: A, B, E = s.lab(), s.lab(), s.lab(); s.br(s.op(f'load i1, ptr {first}'), A, B); s.lbl(A); s.e(f'store i1 false, ptr {first}'); s.jmp(E); s.lbl(B); s.call('void', 'rt_puts', f'i64 {t.r}'); s.jmp(E); s.lbl(E)
            out(b)
        s.gens(gs, f, b); return V('S', s.call('i64', 'rt_send'), C('S'))
    nmath = 0
    def maths(s, f, *v):
        """call of a mathematical function; the first few places get the code itself, which saves the call and lets the loop around it overlap"""
        r = s.call('double', f'rt_{f}', *[f'double {x}' for x in v])
        if f in ('exp', 'log', 'sin', 'cos') and not s.o.small and s.nmath < 8 and (s.i.hot or s.i.loops): s.nmath += 1; s.out[-1] += ' alwaysinline'
        return r
    def fcall(s, e):
        f, args = e.a; t = s.ty(e); I = C('i', 63); SC = C('S')
        if args and s.isdir(args[0]) and id(e) not in s.i.calls:
            if f == 'len': return ci(s.dir[s.vkey(s.i, args[0].a[0])][0][0])
            if f == 'swap':
                q = [s.elem(N('idx', args[0], [y], ln=e.ln)) for y in args[1:]]; x, y = (s.loadp(p, c) for _, p, c in q); s.storep(q[0][1], y, q[0][2]); s.storep(q[1][1], x, q[1][2]); return VOID
        if id(e) in s.i.calls:
            i = s.i.calls[id(e)]; vs = [s.conv(s.ex(x), c) for x, c in zip(args, i.ps)]; rt = s.lt(i.ret) if F(i.ret).k not in ('V', None) else 'void'
            r = s.call(rt, f'f.{i.name}', *[f'{s.lt(c)} {v}' for v, c in zip(vs, i.ps)], cc=s.o.cc+' '); return VOID if rt == 'void' else s.val(r, i.ret)
        if f in s.vals:
            c = F(t); r = 'zeroinitializer'
            for j, x in enumerate(args): v = s.ex(x); r = s.op(f'insertvalue {s.lt(c)} {r}, {s.lt(c.a[j])} {s.conv(v, c.a[j])}, {j}')
            return V('T', r, c)
        if f in s.inf.fields:
            d, z = s.layout(f); vs = [s.ex(x) for x in args]; a = s.call('i64', 'rt_new', f'i64 {z}'); h = s.op(f'trunc i64 {s.op(f"lshr exact i64 {a}, 3")} to i32')
            for j, (n, c) in enumerate(s.inf.fields[f].items()):
                v = vs[j] if j < len(vs) else V('i' if F(c).k != 'T' else 'T', s.zero(c), c, 0) if F(c).k in ('i', None) else s.val(s.zero(c), c)
                c = F(c); ty, sz, x = s.st(c); r = s.conv(s.fresh(v, c), c)
                if x: r = s.op(f'{"fptrunc" if c.k == "f" else "trunc"} {s.lt(c)} {r} to {ty}')
                s.e(f'store {ty} {r}, ptr {s.addr(h, d[n])}, align {4 if c.k == "T" else sz}{s.tag(f"{f}.{n}")}')
            return V('h', h, t)
        if f in ('push', 'insert') :
            if f == 'push': v = s.ex(args[1]); h = s.grown(args[0]); s.push(h.r, v, F(h.t)); return VOID
            h = s.grown(args[0]); c = F(h.t); ec = F(c.a[0])
            i = s.i64(s.ex(args[1])); v = s.into(h.r, s.ex(args[2]), ec, c); s.call('void', 'rt_insert', f'i32 {h.r}', f'i64 {i}', f'i64 {s.st(ec)[1]}', f'i64 {e.ln}'); s.storep(s.at(s.hdr(h.r, 0), i, ec), v, ec); return VOID
        if f == 'join' and args[0].k == 'comp':
            r = s.joined(*args)
            if r: return r
        if f == 'put' and args[0].k == 'call' and args[0].a[0] == 'chr' and id(args[0]) not in s.i.calls: s.call('void', 'rt_char', f'i32 {s.op(f"trunc i64 {s.i64(s.ex(args[0].a[1][0]))} to i32")}'); return VOID
        if f == 'put': s.write([(args[0], '')]) if args[0].k not in ('fmt', 'str') else s.write(args[0].a[0] if args[0].k == 'fmt' else [args[0].a[0]]); return VOID
        v = [s.ex(x) for x in args]; ln = f'i64 {e.ln}'; S1 = lambda r: V('S', r, SC); B = lambda r: V('b', r, C('i', 1)); fd = C('f')
        if f == 'len':
            x = v[0]; c = F(x.t) if x.t else SC
            return V('i', s.op(f'lshr i64 {x.r}, 35') if x.k == 'S' else s.mlen(x.r) if c.k == 'M' else s.op(f'mul i64 {s.hlen(x.r)}, 1'), C('i', 32))
        if f == 'int':
            if v[0].k == 'S': return V('i', s.call('i64', 'rt_int', f'i64 {v[0].r}', ln, f'i1 {"true" if len(v) > 1 else "false"}', f'i64 {s.i64(v[1]) if len(v) > 1 else 0}'), I)
            return V('i', s.op(f'call i64 @llvm.fptosi.sat.i64.f64(double {v[0].r})'), I) if v[0].k == 'f' and [s.decl.setdefault('fptosi', 'declare i64 @llvm.fptosi.sat.i64.f64(double)')] else v[0]
        if f == 'float': return V('f', s.call('double', 'rt_float', f'i64 {v[0].r}', ln) if v[0].k == 'S' else s.conv(v[0], fd), fd)
        if f == 'str':
            if v[0].k == 'S': return v[0]
            s.call('void', 'rt_sbegin'); s.fmt(v[0], ''); return S1(s.call('i64', 'rt_send'))
        if f == 'chr': return S1(s.call('i64', 'rt_chr', f'i64 {s.i64(v[0])}'))
        if f in ('floor', 'ceil'): return V('i', s.fpi(f, v[0].r), I) if v[0].k == 'f' else v[0]
        if f == 'abs': return V('f', s.call('double', 'llvm.fabs.f64', f'double {v[0].r}'), fd) if v[0].k == 'f' else V('i', s.op(f'call i64 @llvm.abs.i64(i64 {s.i64(v[0])}, i1 false)') if [s.decl.setdefault('abs', 'declare i64 @llvm.abs.i64(i64, i1)')] else '', I)
        if f == 'ones': return V('i', s.call('i64', 'llvm.ctpop.i64', f'i64 {s.i64(v[0])}'), C('i', 8))
        if f == 'sqrt': return V('f', s.call('double', 'llvm.sqrt.f64', f'double {s.conv(v[0], fd)}'), fd)
        if f in ('exp', 'log', 'sin', 'cos', 'tan', 'atan', 'atan2', 'pow'): return V('f', s.maths(f, *[s.conv(x, fd) for x in v]), fd)
        if f == 'pop':
            h = v[0]; c = F(h.t); ec = F(c.a[0]); n = s.hlen(h.r); s.guard(s.op(f'icmp ne i64 {n}, 0'), e, 4)
            if len(v) > 1:
                i = s.i64(v[1]); s.guard(s.op(f'icmp ult i64 {i}, {n}'), e, 0); r = s.loadp(s.at(s.hdr(h.r, 0), i, ec), ec); s.call('void', 'rt_remove', f'i32 {h.r}', f'i64 {i}', f'i64 {s.st(ec)[1]}'); return r
            m = s.op(f'add nsw i64 {n}, -1'); r = s.loadp(s.at(s.hdr(h.r, 0), m, ec), ec); s.e(f'store i32 {s.op(f"trunc i64 {m} to i32")}, ptr {s.addr(h.r, 4)}, align 4{s.tag("hdr")}'); return r
        if f == 'swap':
            h = v[0]; ec = F(F(h.t).a[0]); n = s.hlen(h.r); i, j = s.i64(v[1]), s.i64(v[2]); s.guard(s.op(f'icmp ult i64 {i}, {n}'), e, 0); s.guard(s.op(f'icmp ult i64 {j}, {n}'), e, 0); d = s.hdr(h.r, 0); p, q = s.at(d, i, ec), s.at(d, j, ec); x, y = s.loadp(p, ec), s.loadp(q, ec); s.storep(p, y, ec); s.storep(q, x, ec); return VOID
        if f == 'clear':
            if F(v[0].t).k == 'M': s.call('void', 'rt_mclear', f'i32 {v[0].r}')
            else: s.e(f'store i32 0, ptr {s.addr(v[0].r, 4)}, align 4{s.tag("hdr")}')
            return VOID
        if f == 'resize': s.call('void', 'rt_resize', f'i32 {v[0].r}', f'i64 {s.i64(v[1])}', f'i64 {s.st(F(v[0].t).a[0])[1]}'); return VOID
        if f == 'del': c = F(v[0].t); k, kd, es = s.key(c, [args[1]]); s.call('void', 'rt_mdel', f'i32 {v[0].r}', f'i64 {k}', f'i64 {kd}', f'i64 {es}'); return VOID
        if f == 'get':
            c = F(v[0].t); k, kd, es = s.key(c, [args[1]]); q = s.slot(s.lt(c.a[1])); s.e(f'store {s.lt(c.a[1])} {s.conv(v[2], c.a[1])}, ptr {q}'); A, B2 = s.lab(), s.lab(); s.br(s.call('i1', 'rt_mhas', f'i32 {v[0].r}', f'i64 {k}', f'i64 {kd}', f'i64 {es}'), A, B2); s.lbl(A)
            s.e(f'store {s.lt(c.a[1])} {s.loadv(s.op(f"getelementptr i8, ptr @H, i64 {s.call("i64", "rt_mget", f"i32 {v[0].r}", f"i64 {k}", f"i64 {kd}", f"i64 {es}")}"), c.a[1]).r}, ptr {q}'); s.jmp(B2); s.lbl(B2); return s.val(s.op(f'load {s.lt(c.a[1])}, ptr {q}'), c.a[1])
        if f == 'split': return V('h', s.call('i32', 'rt_split', f'i64 {v[0].r}', f'i64 {v[1].r if len(v) > 1 else 0}'), t)
        if f == 'join': return S1(s.call('i64', 'rt_join', f'i32 {v[0].r}', f'i64 {v[1].r}'))
        if f == 'find': return V('i', s.call('i64', 'rt_find', f'i64 {v[0].r}', f'i64 {v[1].r}', f'i64 {s.i64(v[2]) if len(v) > 2 else 0}'), I)
        if f == 'replace': return S1(s.call('i64', 'rt_replace', *[f'i64 {x.r}' for x in v]))
        if f in ('upper', 'lower'): return S1(s.call('i64', 'rt_case', f'i64 {v[0].r}', f'i32 {int(f == "upper")}'))
        if f == 'trim': return S1(s.call('i64', 'rt_trim', f'i64 {v[0].r}'))
        if f in ('starts', 'ends'): return B(s.call('i1', f'rt_{f}', f'i64 {v[0].r}', f'i64 {v[1].r}'))
        if f == 'sort': return s.sortlist(v[0], e, args[0])
        if f == 'rev':
            if v[0].k == 'S': return S1(s.call('i64', 'rt_srev', f'i64 {v[0].r}'))
            ec = F(t.a[0]); n = s.hlen(v[0].r); h = s.call('i32', 'rt_list', f'i64 {n}', f'i64 {s.st(ec)[1]}'); s.forrange('0', n, '1', lambda i, nx: s.storep(s.at(s.hdr(h, 0), i, ec), s.loadp(s.at(s.hdr(v[0].r, 0), s.op(f'sub i64 {s.op(f"sub i64 {n}, 1")}, {i}'), ec), ec), ec)); return V('h', h, t)
        if f == 'copy':
            c = F(v[0].t)
            if c.k == 'M': return V('h', s.call('i32', 'rt_mcopy', f'i32 {v[0].r}', f'i64 {s.kwords(c.a[0])+s.words(c.a[1])}'), t)
            return V('h', s.call('i32', 'rt_sub', f'i32 {v[0].r}', 'i64 0', f'i64 {1 << 62}', f'i64 {s.st(c.a[0])[1]}', 'i64 0'), t)
        if f in ('keys', 'vals'):
            c = F(v[0].t); ec = F(t.a[0]); n = s.mlen(v[0].r); h = s.call('i32', 'rt_list', f'i64 {n}', f'i64 {s.st(ec)[1]}'); off = s.koff(c.a[0]) if f == 'keys' else s.kwords(c.a[0])
            s.eachslot(v[0].r, c, lambda i, q: s.storep(s.at(s.hdr(h, 0), i, ec), s.loadv(q, c.a[f == 'vals'], off), ec)); return V('h', h, t)
        if f == 'read': return S1(s.call('i64', 'rt_read', f'i64 {v[0].r}', ln))
        if f == 'write': s.call('void', 'rt_write', f'i64 {v[0].r}', f'i64 {v[1].r}', ln); return VOID
        if f == 'exit': s.call('void', 'rt_exit', f'i64 {s.i64(v[0])}'); return VOID
        if f == 'flush': s.call('void', 'rt_flush'); return VOID
        if f == 'run': return V('i', s.call('i64', 'rt_run', f'i32 {v[0].r}'), I)
        if f == 'env': return S1(s.call('i64', 'rt_env', f'i64 {v[0].r}'))
        if f == 'exepath': return S1(s.call('i64', 'rt_exepath'))
        if f == 'warn': s.call('void', 'rt_warn', f'i64 {v[0].r}'); return VOID
        if f in ('has', 'drop'): return V('i', s.call('i64', 'rt_'+f, f'i64 {v[0].r}'), I)
        if f == 'bytes': return S1(s.call('i64', 'rt_bytes', f'i32 {v[0].r}', f'i64 {s.st(F(v[0].t).a[0])[1]}'))
        if f == 'bits': return V('i', s.op(f'bitcast double {s.conv(v[0], fd)} to i64'), I)
        if f == 'mulhi': return V('i', s.op(f'trunc i128 {s.op(f"lshr i128 {s.op(f"mul i128 {s.op(f"zext i64 {s.i64(v[0])} to i128")}, {s.op(f"zext i64 {s.i64(v[1])} to i128")}")}, 64")} to i64'), I)
        raise Err(f'line {e.ln}: unknown function {f}')
