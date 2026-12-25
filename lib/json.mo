# j=json text;  j.at("key") j.at(0) by position;  j.k kind: 0 null 1 false 2 true 3 int 4 float 5 string 6 list 7 object
# j.i int, j.f float, j.s string, j.a list of values, j.o list of keys;  str j gives text again
struct J k i f s a o
jnil=J(0,0,0.0,"",[],[])
jpos=0
jsrc=""
json(t)=
 global jpos,jsrc
 jsrc=t
 jpos=0
 v=jval()
 jskip()
 if jpos<len t: jfail()
 v
jfail()=
 "json: syntax error at byte {jpos}"
 exit 1
jskip()=
 global jpos
 while jpos<len jsrc and jsrc[jpos]<=32: jpos+=1
jstr()=
 global jpos
 a=jpos+1
 e=a
 x=0
 while e<len jsrc and jsrc[e]!='"':
  if jsrc[e]=='\\':
   x=1
   e+=1
  e+=1
 if e>=len jsrc: jfail()
 jpos=e+1
 s=jsrc[a:e]
 if not x: return s
 r=""
 i=0
 while i<len s:
  c=s[i]
  if c!='\\':
   j=i
   while j<len s and s[j]!='\\': j+=1
   r+=s[i:j]
   i=j
   continue
  c=s[i+1]
  i+=2
  if c=='u':
   u=jhex s[i:i+4]
   i+=4
   if u>>10==54 and i+6<=len s:
    u=65536+((u&1023)<<10)+(jhex(s[i+2:i+6])&1023)
    i+=6
   if u<128: r+=chr u
   elif u<2048: r+=chr(192|u>>6)+chr(128|u&63)
   elif u<65536: r+=chr(224|u>>12)+chr(128|u>>6&63)+chr(128|u&63)
   else: r+=chr(240|u>>18)+chr(128|u>>12&63)+chr(128|u>>6&63)+chr(128|u&63)
  else: r+=c=='n'?"\n":c=='t'?"\t":c=='r'?"\r":c=='b'?"\x08":c=='f'?"\x0c":chr c
 r
jhex(s)=
 r=0
 for c in s: r=r*16+(c<58?c-48:(c|32)-87)
 r
jval()=
 global jpos
 jskip()
 if jpos>=len jsrc: jfail()
 c=jsrc[jpos]
 if c=='"': return J(5,0,0.0,jstr(),nil,nil)
 if c=='[' or c=='{':
  a=[]
  o=[]
  m=c=='{'
  z=c+2
  jpos+=1
  jskip()
  if jsrc[jpos]==z: jpos+=1
  else:
   while 1:
    if m:
     jskip()
     o.push(jstr())
     jskip()
     if jsrc[jpos]!=':': jfail()
     jpos+=1
    a.push(jval())
    jskip()
    c=jsrc[jpos]
    jpos+=1
    if c==z: break
    if c!=',': jfail()
  return J(6+m,0,0.0,"",a,o)
 e=jpos
 d=0
 while e<len jsrc and (jsrc[e]>='0' and jsrc[e]<='9' or jsrc[e] in "+-.eE" or jsrc[e]>='a' and jsrc[e]<='z'):
  if jsrc[e] in ".eE": d=1
  e+=1
 s=jsrc[jpos:e]
 jpos=e
 if s=="true": return J(2,1,1.0,"",nil,nil)
 if s=="false": return J(1,0,0.0,"",nil,nil)
 if s=="null": return jnil
 if d: return J(4,0,float s,"",nil,nil)
 i=int s
 J(3,i,float i,"",nil,nil)
at(j,k)=
 for i,x in j.o: if x==k: return j.a[i]
 jnil
jout=""
jesc(s)=
 global jout
 jout+="\""
 a=0
 for i,c in s:
  if c<32 or c=='"' or c=='\\':
   jout+=s[a:i]
   a=i+1
   jout+=c=='"'?"\\\"":c=='\\'?"\\\\":c=='\n'?"\\n":c=='\t'?"\\t":c=='\r'?"\\r":c==8?"\\b":c==12?"\\f":"\\u{c:04x}"
 jout+=s[a:]
 jout+="\""
jdump(j)=
 global jout
 k=j.k
 if k==5: jesc j.s
 elif k==3: jout+=str j.i
 elif k==4:
  s=str j.f
  jout+=s
  if not '.' in s: jout+=".0"
 elif k<3: jout+=k==0?"null":k==1?"false":"true"
 else:
  jout+=k==6?"[":"{{"
  for i,x in j.a:
   if i: jout+=","
   if k==7:
    jesc j.o[i]
    jout+=":"
   jdump x
  jout+=k==6?"]":"}}"
J_str(j)=
 global jout
 jout=""
 jdump j
 jout
