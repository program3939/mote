struct R name dept pay
rows=[]
for i,l in lines:
 if i==0 or not len l: continue
 f=l.split(",")
 rows.push(R(f[0].trim(),f[1].trim(),float f[2]))
by={}
for r in rows: by[r.dept].push(r)
for d in sort keys by:
 q=by[d]
 m=sum(r in q: r.pay)/len q
 top=sort r in q: -r.pay
 "{d:10}|{len q:3}|{m:10.2}|{top[0].name}"
"total {sum(r in rows: r.pay):.1}"
[r in rows,r.pay>50: r.name].join("+")
