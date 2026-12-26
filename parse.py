"""Mote 2 front end: lexer and parser.  Loop variables get unique names here, everything else is resolved by infer.py"""
import re, os

class Err(Exception): pass

class N:
    """AST node: kind, children tuple, line"""
    __slots__ = ('k', 'a', 'ln', 'rec')                     # rec: name of the table an array expression refers to while it is being filled
    def __init__(s, k, *a, ln=0): s.k, s.a, s.ln, s.rec = k, a, ln, None
    def __repr__(s): return f'({s.k} {" ".join(map(repr, s.a))})'

QUANT = {'sum', 'prod', 'max', 'min', 'count', 'any', 'all', 'argmax', 'argmin', 'sort'}
KEY = {'for', 'while', 'if', 'elif', 'else', 'in', 'and', 'or', 'not', 'return', 'break', 'continue', 'struct', 'use', 'nil', 'global', 'pass'} | (QUANT - {'sort'})
PREFIX = {'len', 'sqrt', 'abs', 'int', 'float', 'str', 'floor', 'ceil', 'chr', 'sort', 'rev', 'ones', 'exp', 'log', 'sin', 'cos', 'tan', 'atan', 'put', 'pop', 'keys', 'vals', 'copy', 'trim', 'upper', 'lower', 'read', 'exit', 'bytes', 'clear', 'bits', 'tally'}
TYPED = {'u8', 'u16', 'i32', 'u32', 'i64', 'f32', 'f64'}

TOK = re.compile(r'''
 (?P<ws>[ \t]+|\#[^\n]*)
|(?P<num>0x[0-9a-fA-F_]+|0b[01_]+|(?:\d[\d_]*\.(?![.A-Za-z_])\d*|\.\d+|\d[\d_]*)(?:[eE][+-]?\d+)?)
|(?P<id>[A-Za-z_]\w*)
|(?P<str>"(?:\\.|[^"\\])*")
|(?P<chr>'(?:\\.|[^'\\])')
|(?P<op>\*\*=|\*\*|//=|//|\.\.=|\.\.|==|!=|<=|>=|<<=|>>=|>>>|<<|>>|[-+*/%&|^]=|[-+*/%&|^~<>=()\[\]{},:;?.])
''', re.X)
ESC = {'n': '\n', 't': '\t', 'r': '\r', '0': '\0', 'e': '\x1b'}

def unesc(s):
    out, i, b = [], 0, s.encode('utf-8', 'surrogateescape').decode('latin1')
    while i < len(b):
        c = b[i]
        if c == '\\':
            i += 1; c = b[i]
            if c == 'x': c = chr(int(b[i+1:i+3], 16)); i += 2
            else: c = ESC.get(c, c)
        out.append(c); i += 1
    return ''.join(out).encode('latin1')

def lex(src):
    out, ind, depth = [], [0], 0
    for ln, line in enumerate(src.split('\n'), 1):
        body = line.lstrip(' \t')
        if not body or body[0] == '#': continue
        if depth == 0:
            w = len(line.expandtabs(8)) - len(line.expandtabs(8).lstrip(' '))
            if w > ind[-1]: ind.append(w); out.append(('INDENT', None, ln, 0))
            while w < ind[-1]: ind.pop(); out.append(('DEDENT', None, ln, 0))
            if w != ind[-1]: raise Err(f'line {ln}: inconsistent indentation')
        p = 0
        while p < len(line):
            if line[p] == '"':                                  # strings may contain {expressions with "strings"}
                q, d = p+1, 0
                while True:
                    if q >= len(line): raise Err(f'line {ln}: unclosed string' + (' (write {{ for a literal brace)' if d else ''))
                    c = line[q]
                    if c == '\\': q += 2; continue
                    if c in '{}' and line[q+1:q+2] == c and d == 0: q += 2; continue
                    if c == '{': d += 1
                    elif c == '}': d -= d > 0
                    elif c == '"':
                        if d == 0: break
                        q += 1
                        while q < len(line) and line[q] != '"': q += 1 + (line[q] == '\\')
                    q += 1
                out.append(('str', line[p+1:q], ln, p > 0 and line[p-1] in ' \t')); p = q+1; continue
            m = TOK.match(line, p)
            if not m: raise Err(f'line {ln}: unexpected character {line[p]!r}')
            sp = p > 0 and line[p-1] in ' \t'; p = m.end(); k = m.lastgroup; t = m.group()
            if k == 'ws': continue
            if k == 'num':
                t = t.replace('_', '')
                if t[:2] in ('0x', '0b'): v = int(t, 0)
                elif '.' in t: v = float(t)
                else:
                    v = float(t) if 'e' in t.lower() else int(t)
                    if isinstance(v, float) and v < 1 << 63 and v == int(v): v = int(v)
                out.append(('num', v, ln, sp))
            elif k == 'str': out.append(('str', t[1:-1], ln, sp))
            elif k == 'chr': out.append(('num', unesc(t[1:-1])[0], ln, sp))
            elif k == 'id': out.append(('kw' if t in KEY else 'id', t, ln, sp))
            else:
                if t in '([{': depth += 1
                if t in ')]}': depth -= 1
                out.append(('op', t, ln, sp))
        if depth == 0: out.append(('NL', None, ln, 0))
    while len(ind) > 1: ind.pop(); out.append(('DEDENT', None, 0, 0))
    out.append(('EOF', None, 0, 0)); return out

BIN = [('or',), ('and',), None, ('==', '!=', '<', '<=', '>', '>=', 'in'), ('|',), ('^',), ('&',), ('<<', '>>', '>>>'), ('+', '-'), ('*', '/', '//', '%')]
CMP, ADD = 3, 8

class Parser:
    def __init__(s, src, path='.', shared=None):
        s.t = lex(src); s.p = 0; s.path = path
        if shared: s.funcs, s.structs, s.used, s.uid = shared.funcs, shared.structs, shared.used, shared.uid
        else: s.funcs, s.structs, s.used, s.uid = {}, {}, set(), [0]
        s.scope = {}; s.quantlocal = None            # name -> unique name of loop variables and quantifier locals
        s.assigned = set(); s.fn = None

    # --- token helpers
    def err(s, m):
        k, v, ln, _ = s.t[s.p]; raise Err(f'line {ln or s.t[s.p-1][2]}: {m}' + (f', found {v!r}' if v is not None else ''))
    def pk(s, o=0): return s.t[min(s.p+o, len(s.t)-1)]
    def at(s, v, o=0): t = s.pk(o); return t[0] in ('op', 'kw') and t[1] == v
    def eat(s, v):
        if s.at(v): s.p += 1; return True
        return False
    def need(s, v):
        if not s.eat(v): s.err(f'expected {v!r}')
    def isid(s, o=0): return s.pk(o)[0] == 'id'
    def ident(s):
        if not s.isid(): s.err('expected a name')
        s.p += 1; return s.t[s.p-1][1]
    def ln(s): return s.pk()[2]
    def discard(s):
        """_=e throws a value away; every use is independent"""
        n = s.fresh('_'); s.fn.add(n) if isinstance(s.fn, set) else None; s.assigned.add(n); return n
    def fresh(s, n): s.uid[0] += 1; return f'{n}.{s.uid[0]}'

    # --- statements
    def program(s):
        out = []
        s.fnames = s.fnames | {s.t[i][1] for i in range(len(s.t)-1) if s.t[i][0] == 'id' and s.t[i+1][:2] == ('op', '(') and (i == 0 or s.t[i-1][0] in ('NL', 'DEDENT')) and s.fnat(i)}
        for i, t in enumerate(s.t):                       # structs and functions may be used before their definition
            if t[:2] == ('kw', 'struct'): s.structs.setdefault(s.t[i+1][1], None)
        while s.pk()[0] != 'EOF': s.line(out)
        return out
    def line(s, out):
        while True:
            r = s.stmt()
            if r: out.extend(r) if isinstance(r, list) else out.append(r)
            if s.eat(';'):
                if s.pk()[0] == 'NL': break
                continue
            break
        if s.pk()[0] == 'NL': s.p += 1
        elif s.pk()[0] not in ('DEDENT', 'EOF') and s.t[s.p-1][0] not in ('DEDENT', 'NL'): s.err('syntax error')
    def suite(s):
        out = []
        if s.pk()[0] == 'NL':
            s.p += 1
            if s.pk()[0] != 'INDENT': s.err('expected an indented block')
            s.p += 1
            while s.pk()[0] != 'DEDENT': s.line(out)
            s.p += 1; return out
        while True:
            r = s.stmt()
            if r: out.extend(r) if isinstance(r, list) else out.append(r)
            if s.at(';'): s.p += 1; continue
            return out
    def fnat(s, i): q, s.p = s.p, i; r = s.isfunc(); s.p = q; return r
    def isfunc(s):
        if not (s.isid() and s.at('(', 1)): return False
        d, i = 0, s.p+1
        while True:
            k, v = s.t[i][:2]
            if k in ('NL', 'EOF'): return False
            if v == '(' and k == 'op': d += 1
            if v == ')' and k == 'op':
                d -= 1
                if d == 0: return s.t[i+1][:2] == ('op', '=')
            i += 1

    def stmt(s):
        ln = s.ln(); k, v = s.pk()[:2]
        if k == 'kw':
            if v == 'pass': s.p += 1; return None
            if v == 'use':
                s.p += 1; n = s.ident()
                if n in s.used: return None
                s.used.add(n); f = next((q for q in (os.path.join(s.path, n+'.mo'), os.path.join(os.path.dirname(os.path.realpath(__file__)), 'lib', n+'.mo')) if os.path.exists(q)), None)
                if not f: s.err(f'module {n} not found')
                p = Parser(open(f, encoding='utf-8-sig', errors='surrogateescape').read(), s.path, s); r = p.program(); s.fnames |= p.fnames; s.assigned |= p.assigned; return r
            if v == 'struct':
                s.p += 1; n = s.ident(); f = []
                while s.isid(): f.append(s.ident()); s.eat(',')
                s.structs[n] = f; return None
            if v == 'global':
                s.p += 1; g = [s.ident()]
                while s.eat(','): g.append(s.ident())
                if s.fn: s.fn['global'] |= set(g)
                return None
            if v == 'while':
                s.p += 1; c = s.cond(); s.need(':'); return N('while', c, s.suite(), ln=ln)
            if v == 'if':
                s.p += 1; return s.ifrest(ln)
            if v == 'for':
                s.p += 1; sv = dict(s.scope); g = s.gens(); s.need(':'); b = s.suite(); s.scope = sv; return N('for', g, b, ln=ln)
            if v == 'return':
                s.p += 1
                if s.pk()[0] in ('NL', 'DEDENT', 'EOF') or s.at(';'): return N('return', None, ln=ln)
                return N('return', s.exprs(), ln=ln)
            if v in ('break', 'continue'): s.p += 1; return N(v, ln=ln)
        if s.isfunc() and s.fn is None and s.quantlocal is None: return s.funcdef()
        q = s.p; e = [s.expr()]
        while s.eat(','): e.append(s.expr())
        k, v = s.pk()[:2]
        if k == 'op' and v == '=':
            tg = [e]
            while s.eat('='):
                r = [s.expr()]
                while s.eat(','): r.append(s.expr())
                tg.append(r)
            val = tg.pop(); out = []
            for t in reversed(tg):
                t = [s.target(x) for x in t]
                t = [N('var', s.discard(), ln=ln) if q.k == 'var' and q.a[0] == '_' else q for q in t]
                out.append(N('set', t, val if len(t) > 1 else [s.tup(val, ln)], ln=ln))
                if len(val) == 1 and t[0].k == 'var' and val[0].k not in ('num', 'str'): val = [t[0]]
            return out
        if k == 'op' and len(v) > 1 and v[-1] == '=' and v not in ('==', '!=', '<=', '>=', '..='):
            s.p += 1; r = s.tup(s.exprlist(), ln)
            if len(e) != 1: s.err('bad target')
            return N('aug', s.target(e[0]), v[:-1], r, ln=ln)
        return N('expr', e, ln=ln)
    def cond(s): h, s.header = s.header, True; c = s.expr(); s.header = h; return c
    def ifrest(s, ln):
        c = s.cond(); s.need(':'); a = s.suite(); b = []; q = s.p
        if s.pk()[0] == 'NL' and (s.at('else', 1) or s.at('elif', 1)): s.p += 1
        if s.at('elif'): l2 = s.ln(); s.p += 1; b = [s.ifrest(l2)]
        elif s.eat('else'): s.need(':'); b = s.suite()
        else: s.p = q
        return N('if', c, a, b, ln=ln)
    def exprlist(s):
        r = [s.expr()]
        while s.eat(','): r.append(s.expr())
        return r
    def tup(s, r, ln): return r[0] if len(r) == 1 else N('tup', r, ln=ln)
    def exprs(s): ln = s.ln(); return s.tup(s.exprlist(), ln)
    def target(s, t):
        if t.k == 'tup': return N('tup', [s.target(x) for x in t.a[0]], ln=t.ln)
        if t.k == 'var':
            n = t.a[0]
            if s.quantlocal is not None and '.' not in n and n not in s.quantlocal:       # assignment inside a pure body is local to it
                u = s.fresh(n); s.quantlocal.add(n); s.scope[n] = u; return N('var', u, ln=t.ln)
            s.assigned.add(n); return t
        if t.k in ('idx', 'fld'): return t
        s.err('bad assignment target')
    def funcdef(s):
        ln = s.ln(); name = s.ident(); s.need('('); ps = []
        while not s.eat(')'):
            ps.append(s.ident()); s.eat(',')
        s.need('='); sv = (s.scope, s.assigned); s.scope = {}; s.assigned = set(ps); s.fn = {'global': set()}
        inline = s.pk()[0] != 'NL'; body = s.suite() if not inline else [N('expr', s.exprlist(), ln=ln)]
        if name in s.funcs: raise Err(f'line {ln}: {name} is defined twice')
        s.funcs[name] = dict(name=name, ps=ps, body=body, locals=s.assigned - s.fn['global'], ln=ln); s.scope, s.assigned = sv; s.fn = None
        return None

    # --- generators
    def gens(s):
        g = []; first = True
        while True:
            ln = s.ln()
            if s.isid() and not (not first and s.pk()[1] in s.fnames and s.pk(1)[0] in ('id', 'num', 'str') and not s.at('in', 1)) and (first or not s.known(s.pk()[1]) or s.at('in', 1) and not s.known(s.pk()[1]) or s.names_in()):
                names = [s.ident()]
                if s.at(',') and s.names_in(-1):
                    while s.eat(','): names.append(s.ident())
                if s.at('<') or s.at('<='):
                    inc = s.at('<='); s.p += 1; hi = s.expr(ADD); g.append(N('rng', s.bind(names[0]), N('num', 0), hi, None, inc, ln=ln))
                elif s.eat('in'):
                    lo = s.expr(ADD)
                    if s.at('..') or s.at('..='):
                        inc = s.at('..='); s.p += 1; hi = s.expr(ADD); st = None
                        if s.pk()[:2] == ('id', 'by'): s.p += 1; st = s.expr(ADD)          # only a keyword in this place
                        g.append(N('rng', s.bind(names[0]), lo, hi, st, inc, ln=ln))
                    else: g.append(N('each', [s.bind(n) for n in names], lo, ln=ln))
                else: g.append(N('inf', s.bind(names[0]), ln=ln))
            else: g.append(N('if', s.expr(), ln=ln))
            first = False; s.eat(',')
            if s.at(':') or s.at(')') or s.at(']') or s.pk()[0] in ('NL', 'EOF') or s.at(';'): return g
    def names_in(s, o=0):
        """NAME {, NAME} in"""
        i = s.p+o
        if s.t[i][0] != 'id': return False
        while s.t[i+1][:2] == ('op', ',') and s.t[i+2][0] == 'id': i += 2
        return s.t[i+1][:2] == ('kw', 'in') and (i > s.p+o or not s.known(s.t[i][1]))
    def known(s, n): return n in s.scope or n in s.assigned or s.fn is not None and n in s.gknown or n in s.gknown
    gknown = gpre = frozenset(); fnames = set()
    def bind(s, n): u = s.fresh(n); s.scope[n] = u; return u
    header = False
    def genstart(s):
        if not s.isid(): return False
        if (s.at('<', 1) or s.at('<=', 1) or s.at('in', 1)) and s.header and (s.known(s.pk()[1]) or s.pk()[1] in s.gpre): return False         # if sum a<5:
        if s.at('<', 1) or s.at('<=', 1) or s.at('in', 1) or s.names_in(): return True
        n = s.pk()[1]; return n not in s.fnames and (s.isid(1) or s.at(':', 1)) and not s.known(n) and n not in s.gpre and n not in PREFIX
    def hascolon(s):
        d = q = 0; i = s.p
        while True:
            k, v = s.t[i][:2]
            if k in ('EOF', 'NL'): return False
            if k == 'op':
                if v in '([{': d += 1
                elif v in ')]}':
                    if d == 0: return False
                    d -= 1
                elif v == '?' and d == 0: q += 1
                elif v == ':' and d == 0:
                    if q == 0: return True
                    q -= 1
            i += 1
    def quant(s, kind, close=False):
        sv = (dict(s.scope), s.quantlocal); s.quantlocal = set(); g = s.gens(); ln = s.ln()
        if s.eat(':'):
            if s.pk()[0] == 'NL': b = s.suite()
            else:
                b = []
                while True:
                    q = s.p; sc = (dict(s.scope), set(s.quantlocal)); r = s.stmt()
                    if not isinstance(r, list) and r.k == 'expr': s.p = q; s.scope, s.quantlocal = sc; b.append(N('expr', [s.expr()], ln=ln)); break
                    b.extend(r) if isinstance(r, list) else b.append(r); s.need(';')
        elif kind in ('count', 'any'): b = [N('expr', [N('num', 1)], ln=ln)]
        else: s.err('expected ":"')
        s.scope, s.quantlocal = sv
        if not b or b[-1].k != 'expr': raise Err(f'line {ln}: this block must end with a value')
        body = b[0].a[0][0] if len(b) == 1 and len(b[0].a[0]) == 1 else N('block', b[:-1], s.tup(b[-1].a[0], ln), ln=ln)
        return g, body

    # --- expressions
    def expr(s, lvl=-1):
        if lvl <= -1:
            c = s.expr(0)
            if s.at('?'):
                ln = s.ln(); s.p += 1; a = s.expr(); s.need(':'); return N('cond', c, a, s.expr(), ln=ln)
            return c
        if lvl == len(BIN): return s.unary()
        if BIN[lvl] is None:
            if s.at('not'): ln = s.ln(); s.p += 1; return N('un', 'not', s.expr(lvl), ln=ln)
            return s.expr(lvl+1)
        l = s.expr(lvl+1)
        while s.pk()[0] in ('op', 'kw') and s.pk()[1] in BIN[lvl] or lvl == CMP and s.at('not') and s.at('in', 1):
            if s.at('not'): ln = s.ln(); s.p += 2; l = N('un', 'not', N('bin', 'in', l, s.expr(lvl+1), ln=ln), ln=ln); continue
            ln = s.ln(); o = s.pk()[1]; s.p += 1; r = s.expr(lvl+1); l = N('bin', o, l, r, ln=ln)
            if lvl == CMP and s.pk()[0] == 'op' and s.pk()[1] in BIN[lvl]:
                o2 = s.pk()[1]; s.p += 1; x = s.expr(lvl+1)
                if any(n.k in ('call', 'red', 'comp', 'block') for n in walk(r)):              # a<f()<b: the middle is evaluated once
                    v, w = s.fresh('c'), s.fresh('c'); V = lambda n: N('var', n, ln=ln); l = N('block', [N('set', [V(v)], [l.a[1]], ln=ln), N('set', [V(w)], [r], ln=ln)], N('bin', 'and', N('bin', o, V(v), V(w), ln=ln), N('bin', o2, V(w), x, ln=ln), ln=ln), ln=ln)
                else: l = N('bin', 'and', l, N('bin', o2, r, x, ln=ln), ln=ln)
        return l
    def unary(s):
        ln = s.ln()
        if s.eat('-'):
            x = s.unary(); return N('num', -x.a[0], ln=ln) if x.k == 'num' else N('un', '-', x, ln=ln)
        if s.eat('~'): return N('un', '~', s.unary(), ln=ln)
        if s.eat('+'): return s.unary()
        b = s.postfix()
        if s.at('**') : s.p += 1; return N('bin', '**', b, s.unary(), ln=ln)
        return b
    def args(s, close=')'):
        a = []
        while not s.eat(close):
            a.append(s.expr())
            if not s.at(close): s.need(',')
        return a
    def postfix(s):
        x = s.atom()
        while True:
            ln = s.ln()
            if s.at('[') :
                s.p += 1
                if s.eat(':'): hi = None if s.at(']') else s.expr(); s.need(']'); x = N('slice', x, None, hi, ln=ln); continue
                ix = [s.expr()]
                if s.eat(':'): hi = None if s.at(']') else s.expr(); s.need(']'); x = N('slice', x, ix[0], hi, ln=ln); continue
                while s.eat(','): ix.append(s.expr())
                s.need(']'); x = N('idx', x, ix, ln=ln)
            elif s.at('.') and s.pk(1)[0] in ('id', 'kw'):
                n = s.pk(1)[1]; s.p += 2
                if s.eat('('): x = N('call', n, [x]+s.args(), ln=ln)
                else: x = N('fld', x, n, ln=ln)
            else: return x
    def operand(s):
        """can the next token start an operand (for prefix application of builtins)?"""
        k, v = s.pk()[:2]
        return k in ('num', 'str') or k == 'id' and (v != 'by' or s.known(v)) or k == 'op' and v in ('[', '{', '-', '~') or k == 'kw' and (v in QUANT or v == 'nil')
    def string(s, t, ln):
        """"text {expr:spec} text" """
        parts, i, buf = [], 0, ''
        while i < len(t):
            c = t[i]
            if c == '\\': buf += t[i:i+2]; i += 2; continue
            if c in '{}' and t[i+1:i+2] == c: buf += c; i += 2; continue
            if c == '{':
                d, j, q = 1, i+1, False
                while j < len(t) and d:
                    if t[j] in '([{': d += 1
                    elif t[j] in ')]}': d -= 1
                    j += 1
                if d: raise Err(f'line {ln}: unclosed {{ in string')
                x = t[i+1:j-1]; spec = ''; d = q = 0
                for k, ch in enumerate(x):                 # format spec after a top level colon
                    if ch in '([{': d += 1
                    elif ch in ')]}': d -= 1
                    elif ch == '?' and d == 0: q += 1
                    elif ch == ':' and d == 0:
                        if q: q -= 1; continue
                        if re.fullmatch(r'0?\d*(\.\d+)?[xXbde<>]?|[<>^]\d+|q', x[k+1:]): x, spec = x[:k], x[k+1:]; break
                p = Parser.__new__(Parser); p.__dict__ = dict(s.__dict__); p.t = [(a, b, ln, e) for a, b, _, e in lex(x)]; p.p = 0; e = p.expr()
                if p.pk()[0] != 'NL': raise Err(f'line {ln}: bad expression in string: {x}')
                if buf: parts.append(unesc(buf)); buf = ''
                parts.append((e, spec)); i = j; continue
            buf += c; i += 1
        if buf: parts.append(unesc(buf))
        if all(isinstance(p, bytes) for p in parts): return N('str', b''.join(parts), ln=ln)
        return N('fmt', parts, ln=ln)
    def atom(s):
        k, v, ln, _ = s.pk()
        if k == 'num': s.p += 1; return N('num', v, ln=ln)
        if k == 'str': s.p += 1; return s.string(v, ln)
        if k == 'id':
            s.p += 1; var = v in s.scope or v in s.assigned or v in s.gknown
            if v == 'sort' and not var:
                if s.genstart() and s.hascolon_q(): g, b = s.quant('sort'); return N('red', 'sort', g, b, ln=ln)
                if s.at('('):
                    s.p += 1
                    if s.genstart() and s.hascolon(): g, b = s.quant('sort'); s.need(')'); return N('red', 'sort', g, b, ln=ln)
                    s.p -= 1
            if s.at('(') and not (var and s.t[s.p][3]):
                s.p += 1; a = s.args(); return s.tally(a[0], ln) if v == 'tally' and v not in s.fnames and len(a) == 1 else N('call', v, a, ln=ln)
            if (v in PREFIX or v in s.fnames or v in s.structs) and not var and s.operand():
                if v == 'tally' and v not in s.fnames: return s.tally(s.unary(), ln)
                return N('call', v, [s.unary()], ln=ln)
            if v in TYPED and s.at('['):
                s.p += 1; n = s.expr(); s.need(']'); return N('typed', v, n, ln=ln)
            return N('var', s.scope.get(v, v), ln=ln)
        if k == 'kw':
            s.p += 1
            if v == 'nil': return N('nil', ln=ln)
            if v in QUANT:
                if s.at('('):
                    s.p += 1
                    if s.genstart() and s.hascolon(): g, b = s.quant(v); s.need(')'); return N('red', v, g, b, ln=ln)
                    a = s.args()
                    return N('nary', v, a, ln=ln) if len(a) > 1 else N('redarr', v, a[0], ln=ln)
                if s.genstart(): g, b = s.quant(v); return N('red', v, g, b, ln=ln)
                return N('redarr', v, s.unary(), ln=ln)
            if v == 'not': return N('un', 'not', s.unary(), ln=ln)
        if k == 'op' and v == '(':
            s.p += 1; h, s.header = s.header, False; e = s.args(); s.header = h; return s.tup(e, ln) if e else s.err('empty parentheses')
        if k == 'op' and v == '[':
            s.p += 1
            if s.isid() and s.hascolon(): g, b = s.quant('comp'); s.need(']'); return N('comp', g, b, ln=ln)
            return N('lit', s.args(']'), ln=ln)
        if k == 'op' and v == '{':
            s.p += 1; m = []
            while not s.eat('}'):
                a = s.expr(); b = s.expr() if s.eat(':') else N('num', 1); m.append((a, b))
                if not s.at('}'): s.need(',')
            return N('map', m, ln=ln)
        s.err('unexpected token')
    def tally(s, x, ln):
        """tally x  =  map from every element to its number of occurrences, without storing x"""
        m, w = s.fresh('m'), s.fresh('w'); V = lambda n: N('var', n, ln=ln)
        return N('block', [N('set', [V(m)], [N('map', [], ln=ln)], ln=ln), N('for', [N('each', [w], x, ln=ln)], [N('aug', N('idx', V(m), [V(w)], ln=ln), '+', N('num', 1), ln=ln)], ln=ln)], V(m), ln=ln)
    def hascolon_q(s):
        """sort NAME ... : key   on the rest of the line"""
        d = q = 0; i = s.p
        while True:
            k, v = s.t[i][:2]
            if k in ('EOF', 'NL') or k == 'op' and v in (';', '=') and d == 0: return False
            if k == 'op':
                if v in '([{': d += 1
                elif v in ')]}':
                    if d == 0: return False
                    d -= 1
                elif v == '?' and d == 0: q += 1
                elif v == ':' and d == 0:
                    if q == 0: return True
                    q -= 1
            i += 1

def walk(x):
    """all nodes of a fragment"""
    if isinstance(x, N):
        yield x
        for y in x.a:
            if isinstance(y, (N, list, tuple)): yield from walk(y)
    elif isinstance(x, (list, tuple)):
        for y in x: yield from walk(y)

def parse(src, path='.'):
    # names assigned at top level are known everywhere (functions may read globals defined later)
    p = Parser(src, path); g = set(); t = p.t
    for i in range(len(t)):
        if t[i][0] == 'id' and (i == 0 or t[i-1][0] in ('NL', 'INDENT', 'DEDENT') or t[i-1][1] in (';', '=')):
            j = i
            while t[j+1][:2] == ('op', ',') and t[j+2][0] == 'id': j += 2
            if t[j+1][:2] == ('op', '='): g |= {x[1] for x in t[i:j+1] if x[0] == 'id'}
    p.gpre = g; main = p.program(); return main, p
