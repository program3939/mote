# md5 "text"  ->  hex digest
md5(s)=
 K=[i<64: int(abs(sin(i+1.0))*4294967296)]
 R=[7,12,17,22,5,9,14,20,4,11,16,23,6,10,15,21]
 h=[0x67452301,0xefcdab89,0x98badcfe,0x10325476]
 n=len s
 p=u8[(n+8)//64*64+64]
 for i<n: p[i]=s[i]
 p[n]=128
 for i<8: p[len p-8+i]=n*8>>i*8&255
 w=u32[16]
 for o in 0..len p by 64:
  for i<16: w[i]=p[o+i*4]|p[o+i*4+1]<<8|p[o+i*4+2]<<16|p[o+i*4+3]<<24
  a,b,c,d=h[0],h[1],h[2],h[3]
  for i<64:
   if i<16: f,g=d^b&(c^d),i
   elif i<32: f,g=c^d&(b^c),i*5+1&15
   elif i<48: f,g=b^c^d,i*3+5&15
   else: f,g=c^(b|d^0xffffffff),i*7&15
   f=f+a+K[i]+w[g]&0xffffffff
   r=R[i//16*4+i%4]
   a,d,c,b=d,c,b,b+(f<<r|f>>32-r)&0xffffffff
  h[0]=h[0]+a&0xffffffff
  h[1]=h[1]+b&0xffffffff
  h[2]=h[2]+c&0xffffffff
  h[3]=h[3]+d&0xffffffff
 o=""
 for x in h: for i<4: o+="{x>>i*8&255:02x}"
 o
