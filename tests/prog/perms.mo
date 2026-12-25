perms(a)=
 if len a<2: return [copy a]
 r=[]
 for i,x in a:
  for p in perms(a[:i]+a[i+1:]): r+=[[x]+p]
 r
p=perms [1,2,3,4]
len p
p[5],p[-1]
sort q in [q in perms ["a","b","c"]: q.join("")]: q
sum(q in perms [1,2,3,4,5]: count i<4,q[i]<q[i+1])
sub(a,i,s)=
 if s==0: return 1
 if i==len a or s<0: return 0
 sub(a,i+1,s-a[i])+sub(a,i+1,s)
sub([i in 1..=15: i],0,40)
