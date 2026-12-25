x=1
r()=
 global x
 x=(x*1103515245+12345)%2**31
 x//65536
a=[i<200000: [j<4+r()%12: chr('a'+r()%26)].join("")]
a=sort a
a[0],a[100000],a[-1]
lo=0
n=0
for i<200000:
 k="m{i}"
 l=0
 h=len a
 while l<h:
  m=(l+h)//2
  if a[m]<k: l=m+1
  else: h=m
 n+=l
n
b=[s in a,s==rev s: s]
len b,sum s in a: s.find("ab")>=0
