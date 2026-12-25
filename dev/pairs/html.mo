esc(s)=s.replace("&","&amp;").replace("<","&lt;")
row(i)="<tr><td>{i}</td><td>{esc "item <{i%100}> & co"}</td><td>{i*1.25:.2}</td></tr>\n"
s="<table>\n"
for i<200000: s+=row i
s+="</table>"
len s,s.find("<td>199999</td>"),count(c in s: c=='&')
