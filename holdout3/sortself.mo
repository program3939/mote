use la
n=400000
d=[i<n: rnd 1000000]
res=0
run()=
 global res
 res+=d[rnd n]
 t=sort d
 res=wrap(res+t[rnd n])
for i<10: run()
reset()
t=time
for i<50: run()
"{res} {time-t:.4}"
