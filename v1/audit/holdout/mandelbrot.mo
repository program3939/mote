n=arg
sum y<n x<n:
 a=b=i=0
 while i<50 and a*a+b*b<=4:
  a,b=a*a-b*b+(x*(2/n)-1.5),2*a*b+(y*(2/n)-1)
  i+=1
 i==50 and a*a+b*b<=4
