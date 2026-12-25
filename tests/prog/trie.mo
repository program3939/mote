struct T c n
root=T({},0)
add(w)=
 t=root
 for ch in w:
  if ch not in t.c: t.c[ch]=T({},0)
  t=t.c[ch]
 t.n+=1
walk(t,pre,out)=
 if t.n: out.push((pre,t.n))
 for k in sort keys t.c: walk(t.c[k],pre+chr k,out)
for w in words: add lower trim w
out=[]
walk(root,"",out)
len out
for w,n in out: if n>1: "{w}:{n}"
