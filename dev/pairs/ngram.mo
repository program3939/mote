x=1
s=""
for i<300000:
 x=(x*1103515245+12345)%2**31
 s+=chr('a'+x//65536%6)
c={}
for i<len s-5: c[s[i:i+6]]+=1
len c
b=sort k in c: (-c[k],k)
for k in b[:3]: "{k} {c[k]}"
