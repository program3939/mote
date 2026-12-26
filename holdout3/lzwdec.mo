use la
src=("ABRACADABRA"*90911)[:1000007]
encode(s)=
 d={}
 for i<256: d[chr i]=i
 r=[]
 c=s[0:1]
 for i in 1..len s:
  w=c+s[i:i+1]
  if w in d: c=w
  else:
   k=d[c]
   r.push(k>>8&255)
   r.push(k&255)
   d[w]=len d
   c=s[i:i+1]
 k=d[c]
 r.push(k>>8&255)
 r.push(k&255)
 r
decode(e)=
 if not len e: return ""
 if len e%2: exit 1
 d=[i<256: chr i]
 o=e[0]<<8|e[1]
 r=""
 r+=d[o]
 for i in 2..len e by 2:
  n=e[i]<<8|e[i+1]
  if n<len d:
   w=d[o]+d[n][0:1]
   r+=d[n]
  elif n==len d:
   w=d[o]+d[o][0:1]
   r+=w
  else: return ""
  d.push(w)
  o=n
 r
e=encode src
res=0
d=""
run()=
 global res,d
 d=decode e
 res=wrap(res+len d)
for i<320: run()
t=time
for i<1600: run()
t=time-t
"{wrap(res+(d==src?100000:0))} {t:.4}"
