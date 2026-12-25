struct N done h leaf l r
mk(d)=d?N(0,0,0,mk(d-1),mk(d-1)):N(0,1,1,nil,nil)
cal(t)=
 if t.done: return
 if not t.leaf:
  cal t.l
  cal t.r
  t.h=t.l.h+t.r.h
 t.done=1
ck(t)=t.done and (t.leaf or ck(t.l) and ck(t.r))
tree(d)=
 t=mk d
 cal t
 t
n=max(6,arg)
t=tree(n+1)
"stretch tree of depth {n+1}\t root hash: {t.h} check: {ck t?"true":"false"}"
u=mk n
for d in 4..=n by 2:
 k=1<<n-d+4
 "{k}\t trees of depth {d}\t root hash sum: {sum i<k: tree(d).h}"
cal u
"long lived tree of depth {n}\t root hash: {u.h} check: {ck u?"true":"false"}"
