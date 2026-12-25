"""Mote front end: lexer, parser, resolver (inlining, scoping, range inference)."""
import re

class Err(Exception):
    pass

QUANT = {'sum','prod','max','min','count','any','all','argmax','argmin'}
UNARY = {'sqrt','abs','len','sort','int','float','floor','tally','ones'}
STREAM = {'ints','words','lines','bytes','arg'}
KEY = {'for','while','if','else','in','by','and','or','not'} | QUANT | UNARY | STREAM

TOK = re.compile(r'''
 (?P<ws>[ \t]+|\#[^\n]*)
|(?P<num>0x[0-9a-fA-F_]+|0b[01_]+|(?:\d[\d_]*\.(?!\.)\d*|\.\d+|\d[\d_]*)(?:[eE][+-]?\d+)?)
|(?P<id>[A-Za-z_]\w*)
|(?P<str>"(?:\\.|[^"\\])*")
|(?P<chr>'(?:\\.|[^'\\])')
|(?P<op>\*\*|//=|//|\.\.=|\.\.|==|!=|<=|>=|<<=|>>=|<<|>>|[-+*/%&|^]=|[-+*/%&|^~<>=()\[\],:;?])
''', re.X)

def unesc(s):
    return s.encode().decode('unicode_escape').encode('latin1') if '\\' in s else s.encode()

def lex(src):
    out, ind, depth = [], [0], 0
    for ln, line in enumerate(src.split('\n'), 1):
        body = line.lstrip(' \t')
        if not body or body[0] == '#':
            continue
        if depth == 0:
            w = len(line.expandtabs(8)) - len(line.expandtabs(8).lstrip(' '))
            if w > ind[-1]:
                ind.append(w); out.append(('INDENT', None, ln))
            while w < ind[-1]:
                ind.pop(); out.append(('DEDENT', None, ln))
            if w != ind[-1]:
                raise Err(f'line {ln}: inconsistent indentation')
        p = 0
        while p < len(line):
            m = TOK.match(line, p)
            if not m:
                raise Err(f'line {ln}: unexpected character {line[p]!r}')
            p = m.end(); k = m.lastgroup; t = m.group()
            if k == 'ws':
                continue
            if k == 'num':
                t = t.replace('_', '')
                if t[:2] in ('0x', '0b'):
                    v = int(t, 0)
                elif '.' in t:
                    v = float(t)
                else:
                    v = float(t) if 'e' in t.lower() else int(t)
                    if isinstance(v, float) and v == int(v):
                        v = int(v)
                out.append(('num', v, ln))
            elif k == 'str':
                out.append(('str', unesc(t[1:-1]), ln))
            elif k == 'chr':
                out.append(('num', unesc(t[1:-1])[0], ln))
            elif k == 'id':
                out.append(('kw' if t in KEY else 'id', t, ln))
            else:
                if t in '([': depth += 1
                if t in ')]': depth -= 1
                out.append(('op', t, ln))
        if depth == 0:
            out.append(('NL', None, ln))
    while len(ind) > 1:
        ind.pop(); out.append(('DEDENT', None, 0))
    out.append(('EOF', None, 0))
    return out

BIN = [('or',), ('and',), None, ('==','!=','<','<=','>','>='), ('|',), ('^',), ('&',), ('<<','>>'), ('+','-'), ('*','/','//','%')]
CMP_LEVEL, ADD_LEVEL = 3, 4

class Parser:
    def __init__(s, src):
        s.t = lex(src); s.p = 0; s.funcs = {}; s.bound = set()

    def err(s, m):
        raise Err(f'line {s.t[s.p][2]}: {m} (at {s.t[s.p][1]!r})')
    def pk(s, o=0): return s.t[min(s.p+o, len(s.t)-1)]
    def at(s, v, o=0):
        k, x, _ = s.pk(o); return k in ('op','kw') and x == v
    def eat(s, v):
        if s.at(v): s.p += 1; return True
        return False
    def need(s, v):
        if not s.eat(v): s.err(f'expected {v!r}')
    def isid(s, o=0): return s.pk(o)[0] == 'id'

    # --- statements
    def program(s):
        out = []
        while s.pk()[0] != 'EOF':
            s.line(out)
        return out

    def line(s, out):
        while True:
            r = s.stmt()
            if r: out.append(r)
            if s.eat(';'):
                if s.pk()[0] == 'NL': break
                continue
            break
        if s.pk()[0] == 'NL': s.p += 1
        elif s.pk()[0] not in ('DEDENT', 'EOF') and s.t[s.p-1][0] != 'DEDENT': s.err('syntax error')

    def suite(s):
        """after ':' or '=' : either an indented block or the rest of the line"""
        out = []
        if s.pk()[0] == 'NL':
            s.p += 1
            if s.pk()[0] != 'INDENT': s.err('expected an indented block')
            s.p += 1
            while s.pk()[0] != 'DEDENT': s.line(out)
            s.p += 1
            return out
        while True:
            r = s.stmt()
            if r: out.append(r)
            if s.at(';') : s.p += 1; continue
            return out

    def isfunc(s):
        if not (s.isid() and s.at('(', 1)): return False
        d, i = 0, s.p+1
        while True:
            k, v, _ = s.t[i]
            if k in ('NL', 'EOF'): return False
            if k == 'op':
                if v == '(': d += 1
                if v == ')':
                    d -= 1
                    if d == 0: return s.t[i+1][:2] == ('op', '=')
            i += 1

    def stmt(s):
        if s.eat('while'):
            c = s.expr(); s.need(':'); return ('while', c, s.suite())
        if s.eat('if'):
            c = s.expr(); s.need(':'); a = s.suite(); b = []
            q = s.p
            if s.pk()[0] == 'NL' and s.at('else', 1): s.p += 1
            if s.eat('else'):
                b = [s.stmt()] if s.at('if') else (s.need(':'), s.suite())[1]
            else: s.p = q
            return ('if', c, a, b)
        if s.eat('for'):
            sv = set(s.bound); g = s.gens(); s.need(':'); b = s.suite()
            s.bound = sv | {x for x in s.bound if x not in {y[1] for y in g if y[0] != 'if'}}
            return ('for', g, b)
        if s.isfunc():
            name = s.pk()[1]; s.p += 2; ps = []
            while not s.eat(')'):
                if not s.isid(): s.err('expected parameter name')
                ps.append(s.pk()[1]); s.p += 1; s.eat(',')
            s.need('='); sv = set(s.bound); s.bound |= set(ps)
            s.funcs[name] = (ps, s.suite()); s.bound = sv
            return None
        # assignment?
        q = s.p; e = [s.expr()]
        while s.eat(','): e.append(s.expr())
        k, v, _ = s.pk()
        if k == 'op' and v == '=':
            targets = [e]
            while s.eat('='):
                r = [s.expr()]
                while s.eat(','): r.append(s.expr())
                targets.append(r)
            val = targets.pop(); out = []
            for tg in reversed(targets):
                out.append(s.assign(tg, val))
                if len(val) == 1 and tg[0][0] == 'var' and val[0][0] != 'num': val = [tg[0]]
            return out[0] if len(out) == 1 else ('seq', out)
        if k == 'op' and len(v) > 1 and v[-1] == '=' and v not in ('==','!=','<=','>=','..='):
            s.p += 1; r = s.expr()
            if len(e) != 1: s.err('bad target')
            if e[0][0] == 'var': return s.assign(e, [('bin', v[:-1], e[0], r)])
            if e[0][0] == 'idx': return ('setix', e[0][1], e[0][2], v[:-1], r)
            s.err('bad target')
        return ('expr', e)

    def assign(s, tg, val):
        if len(tg) == 1 and tg[0][0] == 'idx':
            return ('setix', tg[0][1], tg[0][2], None, val[0])
        for t in tg:
            if t[0] != 'var': s.err('bad assignment target')
            s.bound.add(t[1])
        if len(tg) != len(val) and not (len(val) == 1 and val[0][0] == 'stream'): s.err('assignment count mismatch')
        return ('set', [t[1] for t in tg], val)

    # --- generators
    def gens(s):
        g = []
        while True:
            if s.isid() and (not g or s.pk()[1] not in s.bound or s.at('in', 1)):
                n = s.pk()[1]
                if s.at('<', 1) or s.at('<=', 1):
                    inc = s.at('<=', 1); s.p += 2
                    hi = s.expr(ADD_LEVEL); g.append(('rng', n, ('num', 0), hi, ('num', 1), inc)); s.bound.add(n)
                elif s.at('in', 1):
                    s.p += 2; lo = s.expr(ADD_LEVEL)
                    if s.at('..') or s.at('..='):
                        inc = s.at('..='); s.p += 1; hi = s.expr(ADD_LEVEL); st = ('num', 1)
                        if s.eat('by'): st = s.expr(ADD_LEVEL)
                        g.append(('rng', n, lo, hi, st, inc))
                    else: g.append(('each', n, lo))
                    s.bound.add(n)
                elif n not in s.bound or not g:
                    s.p += 1; g.append(('inf', n)); s.bound.add(n)
                else: s.err('bad generator')
            else:
                g.append(('if', s.expr()))
            s.eat(',')
            if s.at(':') or s.at(')') or s.at(']') or s.pk()[0] in ('NL','EOF') or s.at(';') : return g

    def genstart(s):
        """does a generator list start here?"""
        if not s.isid(): return False
        if s.at('<', 1) or s.at('<=', 1) or s.at('in', 1): return True
        return (s.at(':', 1) or s.isid(1)) and s.pk()[1] not in s.bound or s.isid(1)

    def hascolon(s):
        d = q = 0; i = s.p
        while True:
            k, v, _ = s.t[i]
            if k == 'EOF': return False
            if k == 'op':
                if v in '([': d += 1
                elif v in ')]':
                    if d == 0: return False
                    d -= 1
                elif v == '?' and d == 0: q += 1
                elif v == ':' and d == 0:
                    if q == 0: return True
                    q -= 1
            i += 1

    def quant(s, kind, close=None):
        sv = set(s.bound); g = s.gens()
        if s.eat(':'):
            if s.pk()[0] == 'NL' and not close: b = s.suite()
            elif close:
                b = s.suite()
            else:                                   # assignments; ...; value
                b = []
                while True:
                    q, bd = s.p, set(s.bound); r = s.stmt()
                    if r[0] == 'expr': s.p, s.bound = q, bd; b.append(('expr', [s.expr()])); break
                    b.append(r); s.need(';')
        elif kind in ('count', 'any'): b = [('expr', [('num', 1)])]
        else: s.err('expected ":"')
        s.bound = sv
        body = b[0][1][0] if len(b) == 1 and b[0][0] == 'expr' and len(b[0][1]) == 1 else ('block', b)
        return g, body

    # --- expressions
    def expr(s, lvl=-1):
        if lvl <= -1:
            c = s.expr(0)
            if s.eat('?'):
                a = s.expr(); s.need(':'); return ('cond', c, a, s.expr())
            return c
        if lvl == len(BIN): return s.unary()
        if BIN[lvl] is None:
            if s.eat('not'): return ('un', 'not', s.expr(lvl))
            return s.expr(lvl+1)
        l = s.expr(lvl+1)
        while s.pk()[0] in ('op', 'kw') and s.pk()[1] in BIN[lvl]:
            o = s.pk()[1]; s.p += 1; r = s.expr(lvl+1)
            l = ('bin', o, l, r)
            if lvl == CMP_LEVEL and s.pk()[0] == 'op' and s.pk()[1] in BIN[lvl]:   # a<b<c
                o2 = s.pk()[1]; s.p += 1; l = ('bin', 'and', l, ('bin', o2, r, s.expr(lvl+1)))
        return l

    def unary(s):
        if s.eat('-'):
            x = s.unary(); return ('num', -x[1]) if x[0] == 'num' else ('un', '-', x)
        if s.eat('~'): return ('un', '~', s.unary())
        if s.eat('+'): return s.unary()
        b = s.postfix()
        if s.eat('**'): return ('bin', '**', b, s.unary())
        return b

    def postfix(s):
        x = s.atom()
        while s.at('['):
            s.p += 1
            if s.eat(':'):
                hi = s.expr(); s.need(']'); x = ('slice', x, None, hi); continue
            ix = [s.expr()]
            if s.eat(':'):
                hi = None if s.at(']') else s.expr(); s.need(']'); x = ('slice', x, ix[0], hi); continue
            while s.eat(','): ix.append(s.expr())
            s.need(']')
            x = ('idx', x[1], x[2]+ix) if x[0] == 'idx' else ('idx', x, ix)
        return x

    def atom(s):
        k, v, _ = s.pk()
        if k == 'num': s.p += 1; return ('num', v)
        if k == 'str': s.p += 1; return ('str', v)
        if k == 'id':
            s.p += 1
            if s.at('('):
                s.p += 1; a = []
                while not s.eat(')'):
                    a.append(s.expr())
                    if not s.at(')'): s.need(',')
                return ('call', v, a)
            return ('var', v)
        if k == 'kw':
            s.p += 1
            if v in STREAM: return ('stream', v)
            if v in QUANT:
                if s.at('('):
                    s.p += 1
                    if s.genstart() and s.hascolon():
                        g, b = s.quant(v, ')'); s.need(')'); return ('red', v, g, b)
                    a = [s.expr()]
                    while s.eat(','): a.append(s.expr())
                    s.need(')')
                    if len(a) > 1: return ('nary', v, a)
                    x = a[0]
                    while s.at('['): s.err('index a parenthesised value via a name')
                    return ('redarr', v, x)
                if s.genstart(): g, b = s.quant(v); return ('red', v, g, b)
                return ('redarr', v, s.unary())
            if v in UNARY: return ('fn', v, s.unary())
            if v == 'not': return ('un', 'not', s.unary())
        if k == 'op' and v == '(':
            s.p += 1; e = s.expr(); s.need(')'); return e
        if k == 'op' and v == '[':
            s.p += 1
            if s.isid() and s.hascolon():
                g, b = s.quant('comp', ']'); s.need(']'); return ('comp', g, b)
            a = []
            while not s.eat(']'):
                a.append(s.expr())
                if not s.at(']'): s.need(',')
            return ('lit', a)
        s.err('unexpected token')


# ---------------------------------------------------------------- resolver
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
    def go(st):
        if st[0] == 'set': out.extend(st[1])
        elif st[0] == 'seq': [go(x) for x in st[1]]
        elif st[0] == 'setix' and st[1][0] == 'var': out.append(st[1][1])
        elif st[0] == 'while': [go(x) for x in st[2]]
        elif st[0] == 'for': [go(x) for x in st[2]]
        elif st[0] == 'if': [go(x) for x in st[2]+st[3]]
    for st in b: go(st)
    return out

class Resolver:
    def __init__(s, funcs):
        s.f = funcs; s.n = 0; s.genv = {}; s.rec = set(); s.recbody = {}
        calls = {k: {x[1] for x in walk(v[1]) if x[0] == 'call'} for k, v in funcs.items()}
        for k in funcs:
            seen, todo = set(), list(calls[k])
            while todo:
                x = todo.pop()
                if x in seen or x not in calls: continue
                seen.add(x); todo += calls[x]
            if k in seen: s.rec.add(k)

    def fresh(s, n):
        s.n += 1; return f'{n.split(".")[0]}.{s.n}'

    def run(s, prog):
        out = s.block(prog, s.genv)
        done = set()
        for k in sorted(s.rec):
            ps, body = s.f[k]; env = dict(s.genv); ids = []
            for p in ps: env[p] = s.fresh(p); ids.append(env[p])
            for a in dict.fromkeys(assigned(body)):
                if a not in ps: env[a] = s.fresh(a)
            s.recbody[k] = (ids, ('block', s.block(body, env)))
        return out, s.recbody

    def block(s, b, env):
        out = []
        for st in b:
            r = s.stmt(st, env)
            out.extend(r[1]) if r[0] == 'seq' else out.append(r)
        return out

    def bind(s, n, env):
        if n not in env or isinstance(env[n], tuple): env[n] = s.fresh(n)
        return env[n]

    def stmt(s, st, env):
        k = st[0]
        if k == 'seq': return ('seq', [s.stmt(x, env) for x in st[1]])
        if k == 'set':
            selfdef = len(st[1]) == 1 and st[1][0] not in env and st[2][0][0] == 'comp'
            if selfdef: s.bind(st[1][0], env)            # recurrence: a=[i<n: ... a[i-1] ...]
            v = [s.expr(e, env) for e in st[2]]
            return ('set', [s.bind(n, env) for n in st[1]], v)
        if k == 'setix':
            return ('setix', s.expr(st[1], env), [s.expr(e, env) for e in st[2]], st[3], s.expr(st[4], env))
        if k == 'while':
            c = s.expr(st[1], env); return ('while', c, s.block(st[2], env))
        if k == 'if':
            c = s.expr(st[1], env); return ('if', c, s.block(st[2], env), s.block(st[3], env))
        if k == 'expr': return ('expr', [s.expr(e, env) for e in st[1]])
        if k == 'for':
            names = [g[1] for g in st[1] if g[0] != 'if']; old = {n: env.get(n) for n in names}
            g, b = s.quant(st[1], st[2], env, False)
            for n in names:
                if old[n] is None: env.pop(n, None)
                else: env[n] = old[n]
            return ('for', g, b)
        raise Err(f'statement {k}')

    def quant(s, gens, body, env, pure):
        """resolve generators + body. pure: quantifier (assignments are local)"""
        env2 = dict(env) if pure else env
        out = []; loc = {}
        for g in gens:
            if g[0] == 'if': out.append(('if', s.expr(g[1], env2))); continue
            rest = [s.expr(x, env2) for x in g[2:] if isinstance(x, tuple)]
            u = s.fresh(g[1]); env2[g[1]] = u; loc[g[1]] = u
            if g[0] == 'rng': out.append(('rng', u, rest[0], rest[1], rest[2], g[5]))
            elif g[0] == 'each': out.append(('each', u, rest[0]))
            else: out.append(('inf', u))
        stm = body if isinstance(body, list) else (body[1] if body[0] == 'block' else [('expr', [body])])
        pre = []
        for a in dict.fromkeys(assigned(stm)):
            if a in loc or (pure and isinstance(env2.get(a), str)):
                u = s.fresh(a); pre.append(('set', [u], [('var', env2[a])])); env2[a] = u
            elif pure: env2[a] = s.fresh(a)
        b = pre + s.block(stm, env2)
        for i, g in enumerate(out):
            if g[0] == 'inf':
                for x in walk([b, [q for q in out if q[0] == 'if']]):
                    if x[0] == 'idx' and x[1][0] == 'var' and ('var', g[1]) in x[2]:
                        out[i] = ('rng', g[1], ('num', 0), ('dim', x[1], x[2].index(('var', g[1]))), ('num', 1), False); break
                else: raise Err(f'cannot infer the range of {g[1].split(".")[0]!r}; write {g[1].split(".")[0]}<n')
        return out, b

    def expr(s, e, env):
        k = e[0]
        if k in ('num', 'str', 'stream'): return e
        if k == 'var':
            r = env.get(e[1])
            if r is None: raise Err(f'unknown name {e[1]!r}')
            return ('var', r) if isinstance(r, str) else r
        if k == 'bin': return ('bin', e[1], s.expr(e[2], env), s.expr(e[3], env))
        if k == 'un': return ('un', e[1], s.expr(e[2], env))
        if k == 'cond': return ('cond', s.expr(e[1], env), s.expr(e[2], env), s.expr(e[3], env))
        if k == 'idx': return ('idx', s.expr(e[1], env), [s.expr(x, env) for x in e[2]])
        if k == 'slice': return ('slice', s.expr(e[1], env), e[2] and s.expr(e[2], env), e[3] and s.expr(e[3], env))
        if k == 'lit': return ('lit', [s.expr(x, env) for x in e[1]])
        if k == 'nary': return ('nary', e[1], [s.expr(x, env) for x in e[2]])
        if k == 'fn': return ('fn', e[1], s.expr(e[2], env))
        if k == 'redarr':
            u = s.fresh('e'); return ('red', e[1], [('each', u, s.expr(e[2], env))], ('var', u))
        if k == 'block': return s.pure_block(e[1], env)
        if k == 'comp':
            g, b = s.quant(e[1], e[2], env, True); return ('comp', g, s.unblock(b))
        if k == 'red':
            g, b = s.quant(e[2], e[3], env, True); b = s.unblock(b)
            rg = [x for x in g if x[0] != 'if']; cs = [x[1] for x in g if x[0] == 'if']
            if e[1] in ('any', 'all') and len(rg) == 1 and rg[0][0] == 'rng' and g[0][0] != 'if':
                # early-exit search becomes a while loop, which the lane engine can recycle
                _, u, lo, hi, st, inc = rg[0]; h = s.fresh('h'); c = b
                for q in reversed(cs): c = ('bin', 'and', q, c) if e[1] == 'any' else ('bin', 'or', ('un', 'not', q), c)
                go = ('un', 'not', c) if e[1] == 'any' else c
                more = ('bin', '<=' if inc else '<', ('var', u), ('var', h))
                return ('block', [('set', [u], [lo]), ('set', [h], [('bound', hi, inc)]),
                    ('while', ('bin', 'and', more, go), [('set', [u], [('bin', '+', ('var', u), st)])]),
                    ('expr', [more if e[1] == 'any' else ('un', 'not', more)])])
            return ('red', e[1], g, b)
        if k == 'call':
            if e[1] not in s.f: raise Err(f'unknown function {e[1]!r}')
            args = [s.expr(x, env) for x in e[2]]; ps, body = s.f[e[1]]
            if len(ps) != len(args): raise Err(f'{e[1]} takes {len(ps)} arguments')
            if e[1] in s.rec: return ('call', e[1], args)
            env2 = dict(s.genv); asg = set(assigned(body)); pre = []
            for a in asg: env2[a] = s.fresh(a)
            for p, a in zip(ps, args):
                if a[0] in ('var', 'num') and p not in asg: env2[p] = a
                else:
                    u = s.fresh(p); env2[p] = u; pre.append(('set', [u], [a]))
            return s.unblock(pre + s.block(body, env2))
        raise Err(f'expression {k}')

    def pure_block(s, b, env):
        env2 = dict(env)
        for a in dict.fromkeys(assigned(b)): env2[a] = s.fresh(a)
        return s.unblock(s.block(b, env2))

    def unblock(s, b):
        while len(b) and b[-1][0] == 'expr' and len(b[-1][1]) == 1 and b[-1][1][0][0] == 'block': b = b[:-1] + b[-1][1][0][1]
        if len(b) == 1 and b[0][0] == 'expr' and len(b[0][1]) == 1: return b[0][1][0]
        if not b or b[-1][0] != 'expr': raise Err('a block used as a value must end with an expression')
        return ('block', b)
