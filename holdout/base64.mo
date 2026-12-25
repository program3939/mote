A="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
D=[c<256: A.find(chr c)]
enc(s)=
 n=len s
 r=u8[(n+2)//3*4]
 for i<n//3:
  x=s[3*i]<<16|s[3*i+1]<<8|s[3*i+2]
  r[4*i]=A[x>>18]
  r[4*i+1]=A[x>>12&63]
  r[4*i+2]=A[x>>6&63]
  r[4*i+3]=A[x&63]
 k=n//3
 if n%3:
  x=s[3*k]<<16|(n%3==2?s[3*k+1]<<8:0)
  r[4*k]=A[x>>18]
  r[4*k+1]=A[x>>12&63]
  r[4*k+2]=n%3==2?A[x>>6&63]:'='
  r[4*k+3]='='
 r
dec(s)=
 n=len s
 e=(s[n-1]=='=')+(s[n-2]=='=')
 r=u8[n//4*3-e]
 b=0
 for i<(n-e)//4:
  x=D[s[4*i]]<<18|D[s[4*i+1]]<<12|D[s[4*i+2]]<<6|D[s[4*i+3]]
  b|=x
  r[3*i]=x>>16
  r[3*i+1]=x>>8&255
  r[3*i+2]=x&255
 if e:
  k=n//4-1
  x=D[s[4*k]]<<18|D[s[4*k+1]]<<12|(e==1?D[s[4*k+2]]<<6:0)
  b|=x
  r[3*k]=x>>16
  if e==1: r[3*k+1]=x>>8&255
 if b<0: exit 1
 r
t(s,d)=
 a=[c in s: c]
 e=enc a
 if [c in e: chr c].join("")!=d or [c in dec e: chr c].join("")!=s: exit 1
t("hello","aGVsbG8=")
t("world","d29ybGQ=")
s=u8[131072]
for i<len s: s[i]='a'
o=enc s
z=dec o
f(a)=[c in a[:4]: chr c].join("")
u=time
n=sum i<8192: len enc s
"encode {f s}... to {f o}...: {n}, {time-u}"
u=time
n=sum i<8192: len dec o
"decode {f o}... to {f z}...: {n}, {time-u}"
