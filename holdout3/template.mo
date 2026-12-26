use la
F=["John","Jane","Bob","Alice","Charlie","Diana","Sarah","Mike"]
L=["Smith","Johnson","Brown","Taylor","Wilson","Davis","Miller","Jones"]
C=["New York","Los Angeles","Chicago","Houston","Phoenix","San Francisco"]
v={}
v["TITLE"]="Template title"
s="<html><body><h1>{{{{TITLE}}}}</h1><p>Lorem {{ipsum}} dolor {{sit}} amet, consectetur adipiscing elit. Sed do eiusmod tempor incididunt ut labore {{et}} dolore magna aliqua. </p><table>"
for i<50000:
 if i%3==0: s+="<!-- {{comment}} -->"
 s+="<tr><td>{{{{ FIRST_NAME{i} }}}}</td><td>{{{{LAST_NAME{i}}}}}</td><td>{{{{  CITY{i}  }}}}</td>"
 v["FIRST_NAME{i}"]=F[i%8]
 v["LAST_NAME{i}"]=L[i%8]
 v["CITY{i}"]=C[i%6]
 s+="<td>{{balance: {i%100}}}</td></tr>\n"
s+="</table></body></html>"
render()=
 r=""
 p=0
 while 1:
  i=s.find("{{{{",p)
  if i<0: break
  j=s.find("}}}}",i+2)
  if j<0: break
  r+=s[p:i]
  r+=v[s[i+2:j].trim()]
  p=j+2
 r+=s[p:]
 r
res=0
o=""
run()=
 global res,o
 o=render()
 res=wrap(res+len o)
for i<10: run()
t=time
for i<50: run()
t=time-t
"{wrap(res+cs o)} {t:.4}"
