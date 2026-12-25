n=2000
sum y<n x<n:
 a=b=i=0
 while i<200 and a*a+b*b<4:
  a,b=a*a-b*b+(2*x/n-1.5),2*a*b+(2*y/n-1)
  i+=1
 i
