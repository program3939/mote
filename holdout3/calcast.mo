use calc
s=program 11000
res=0
run()=
 global res
 a=parse s
 res+=len a
 if a[-1].k=='=': res+=cs a[-1].s
 res=wrap res
for i<20: run()
t=time
for i<100: run()
"{res} {time-t:.4}"
