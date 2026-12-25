wrap(s,n)=
 r=[]
 l=""
 for w in s.split():
  if len l and len l+1+len w>n:
   r.push(l)
   l=""
  l+=(len l?" ":"")+w
 if len l: r.push(l)
 r
rle(s)=
 r=""
 i=0
 while i<len s:
  j=i
  while j<len s and s[j]==s[i]: j+=1
  r+="{j-i}{chr s[i]}"
  i=j
 r
rom(n)=
 r=""
 for v,t in [(1000,"M"),(900,"CM"),(500,"D"),(400,"CD"),(100,"C"),(90,"XC"),(50,"L"),(40,"XL"),(10,"X"),(9,"IX"),(5,"V"),(4,"IV"),(1,"I")]:
  while n>=v:
   r+=t
   n-=v
 r
caesar(s,k)=[c in s: chr(c>='a' and c<='z'?(c-'a'+k)%26+'a':c)].join("")
for l in wrap("the quick brown fox jumps over the lazy dog and runs away from the angry bear",20): "|{l:20}|"
rle "aaabccddddde"
[n in [1994,2024,49,3999]: rom n].join(" ")
caesar("hello, world",3),caesar(caesar("hello, world",3),-3)
pal(s)=s==rev s
[w in ["level","mote","noon"],pal w: w]
