use la
n=1200000
d=u8[n]
for i<n: d[i]=rnd 256
crc()=
 c=0xffffffff
 for b in d:
  c^=b
  for k<8: c=c&1?c>>1^0xedb88320:c>>1
 c^0xffffffff
res=0
run()=
 global res
 c=rnd 256
 d[rnd n]=c
 res=wrap(res+crc())
for i<19: run()
reset()
t=time
for i<98: run()
"{res} {time-t:.4}"
