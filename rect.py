"""Representation choice: a list of number lists that is only ever used through a[i][j] and always built rectangular becomes one flat matrix."""
from parse import N, walk
from infer import F

def flatten(inf):
    """rewrites the AST in place; returns True when something changed (inference must then run again)"""
    insts, todo = {}, [inf.main]
    while todo:
        i = todo.pop()
        if id(i) not in insts: insts[id(i)] = i; todo += i.calls.values()
    def cand(c): return c.k == 'L' and F(c.a[0]).k == 'L' and F(F(c.a[0]).a[0]).k in ('i', 'f') and not F(F(c.a[0]).a[0]).fix
    cells, rows, bad, use = {}, {}, set(), {}                      # candidate cells, their row cells, rejected ones, AST node -> cells
    for i in insts.values():
        for c in list(i.ty.values())+list(i.vars.values())+i.ps+[i.ret]:
            c = F(c)
            if cand(c): cells[id(c)] = c; rows.setdefault(id(F(c.a[0])), set()).add(id(c))
    if not cells: return False
    for r, o in rows.items():
        if len(o) > 1: bad |= o                                    # rows shared between different tables
    plans = {}
    def row(x, gv):
        """can x build one row whose length does not depend on the outer loop?"""
        if x.k == 'comp' and len(x.a[0]) == 1 and x.a[0][0].k == 'rng' and x.a[0][0].a[3] is None and not any(n.k == 'var' and n.a[0] in gv for n in walk([x.a[0][0].a[1], x.a[0][0].a[2]])): return 'comp'
        if x.k == 'bin' and x.a[0] == '*' and x.a[1].k == 'lit' and len(x.a[1].a[0]) == 1 and not any(n.k == 'var' and n.a[0] in gv for n in walk(x.a[2])): return 'rep'
        if x.k == 'lit' and x.a[0]: return 'lit'
        return None
    for i in insts.values():
        def ty(e): return F(i.ty.get(id(e)))
        def visit(x, par, pos):
            if isinstance(x, (list, tuple)):
                for y in x: visit(y, par, pos)
                return
            if not isinstance(x, N): return
            c = ty(x) if id(x) in i.ty else None
            if c is not None and id(c) in cells:
                use.setdefault(id(x), (x, set()))[1].add(id(c)); ok = True
                if x.k == 'lit': ok = bool(x.a[0]) and all(y.k == 'lit' and len(y.a[0]) == len(x.a[0][0].a[0]) > 0 for y in x.a[0])
                elif x.k == 'comp':
                    b = x.a[1]; ok = len(x.a[0]) == 1 and x.a[0][0].k == 'rng' and x.a[0][0].a[3] is None and row(b, {x.a[0][0].a[0]}) in ('comp', 'rep')
                elif x.k in ('bin', 'typed', 'slice', 'redarr', 'red') or x.k == 'call' and id(x) not in i.calls and x.a[0] not in inf.fields: ok = False
                if ok and par is not None:
                    k = par.k
                    if k == 'idx' and pos == 0: ok = len(par.a[1]) == 2 or gp.get(id(par), (None,))[0] in ('idx', 'len')
                    elif k == 'call': ok = par.a[0] == 'len' or id(par) in i.calls or par.a[0] in inf.fields
                    elif k == 'dim': ok = par.a[1] == 0
                    elif k in ('bin', 'slice', 'redarr', 'each', 'un') or k == 'aug' and pos == 0: ok = False
                if not ok: bad.add(id(c))
            elif c is not None and id(c) in rows:                  # a row: allowed only while building, or directly indexed again
                o = rows[id(c)]; ok = False
                if x.k == 'idx' and len(x.a[1]) == 1 and id(ty(x.a[0])) in o: ok = gp.get(id(x), (None,))[0] in ('idx', 'len')
                elif par is not None and par.k in ('lit', 'comp') and id(ty(par)) in o: ok = True
                if x.k == 'lit' and par is not None and par.k == 'bin' and par.a[0] == '*' and id(par) in builders: ok = True
                if not ok: bad.update(o)
            if x.k == 'comp' and c is not None and id(c) in cells: builders.add(id(x.a[1]))
            for j, y in enumerate(x.a): visit(y, x, j)
        gp = {}; builders = set()
        for x in walk(i.f['body']):
            if x.k == 'idx' and len(x.a[1]) == 1: gp[id(x.a[0])] = ('idx',)
            if x.k == 'call' and x.a[0] == 'len' and id(x) not in i.calls: gp[id(x.a[1][0])] = ('len',)
            if x.k == 'dim' and x.a[1] == 0: gp[id(x.a[0])] = ('len',)
        visit(i.f['body'], None, 0)
    ch = True
    while ch:                                                      # one node, several specialisations: all or nothing
        ch = False
        for x, cs in use.values():
            if cs & bad and not cs <= bad: bad |= cs; ch = True
    good = set(cells)-bad
    if not good: return False
    isg = lambda x: id(x) in use and use[id(x)][1] <= good
    def fix(x):
        if isinstance(x, (list, tuple)):
            for y in x: fix(y)
            return
        if not isinstance(x, N): return
        if x.k == 'idx' and len(x.a[1]) == 1 and x.a[0].k == 'idx' and len(x.a[0].a[1]) == 1 and isg(x.a[0].a[0]): x.a = (x.a[0].a[0], x.a[0].a[1]+x.a[1])
        elif x.k == 'call' and x.a[0] == 'len' and x.a[1][0].k == 'idx' and len(x.a[1][0].a[1]) == 1 and isg(x.a[1][0].a[0]): x.k, x.a = 'dim', (x.a[1][0].a[0], 1)
        elif x.k == 'dim' and x.a[0].k == 'idx' and len(x.a[0].a[1]) == 1 and isg(x.a[0].a[0]): x.a = (x.a[0].a[0], 1)
        elif x.k == 'lit' and isg(x): x.k, x.a = 'mlit', (x.a[0],)
        elif x.k == 'comp' and isg(x) and len(x.a[0]) == 1:
            b = x.a[1]
            if b.k == 'comp': x.a = (x.a[0]+b.a[0], b.a[1])
            else: inf.p.uid[0] += 1; x.a = (x.a[0]+[N('rng', f'j.{inf.p.uid[0]}', N('num', 0, ln=x.ln), b.a[2], None, False, ln=x.ln)], b.a[1].a[0][0])
        fix(x.a)
    seen = set()
    for i in insts.values():
        if id(i.f) not in seen: seen.add(id(i.f)); fix(i.f['body'])
    return True
