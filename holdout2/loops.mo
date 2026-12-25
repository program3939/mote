d=arg
r=int(time*1e6)%10000
a=u32[10000]
for i<10000:
 for j<100000: a[i]+=j%d
 a[i]+=r
a[r]
