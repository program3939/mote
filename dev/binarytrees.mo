struct T l r
mk(d)=d?T(mk(d-1),mk(d-1)):T(nil,nil)
ck(t)=t.l?1+ck(t.l)+ck(t.r):1
n=max(6,arg)
"stretch tree of depth {n+1}\t check: {ck mk(n+1)}"
t=mk n
for d in 4..=n by 2:
 k=1<<n-d+4
 "{k}\t trees of depth {d}\t check: {sum i<k: ck mk d}"
"long lived tree of depth {n}\t check: {ck t}"
