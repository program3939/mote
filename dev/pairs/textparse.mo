s=[i<200000: "{i},{i*7%1000},name{i%97},{i%13}.5"].join("\n")
len s
t=0
f=0.
c={}
for l in s.split("\n"):
 p=l.split(",")
 t+=int(p[0])*int(p[1])
 f+=float p[3]
 c[p[2]]+=1
t,f,len c,c["name5"]
u=upper s
count(x in u: x=='N'),u.find("NAME96"),len s.replace("name","n")
