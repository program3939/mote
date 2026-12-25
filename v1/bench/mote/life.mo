n=1000
g=[y<n x<n: (x*y+x+7*y)%5==0]
for t<500: g=[y x: s=sum a in -1..2 b in -1..2: g[(y+a)%n,(x+b)%n]; s==3 or s==4 and g[y,x]]
sum g
