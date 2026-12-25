t=u32[256]
for i<256:
 c=i
 for k<8: c=c&1?c>>1^0xedb88320:c>>1
 t[i]=c
s=[i<1000000: "abcdefghijklmnopqrstuvwxyz"[i*7%26:i*7%26+1]].join("")
c=0xffffffff
for q<30: for b in s: c=t[(c^b)&255]^c>>8
"{c^0xffffffff:x}"
h=0xcbf29ce484222325
for q<30: for b in s: h=(h^b)*0x100000001b3
"{h>>>1:x}"
