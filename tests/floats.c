#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define _start xstart
#define memcpy xmemcpy
#define memset xmemset
#define memmove xmemmove
#define memcmp xmemcmp
#define floor xfloor
#define ceil xceil
#define trunc xtrunc
#include "rt_test.c"
void mote_main(void){}
const u32 rt_types[4],rt_typeix[4];
static u64 rseed=88172645463325252ULL; static u64 rnd(){rseed^=rseed<<13;rseed^=rseed>>7;rseed^=rseed<<17;return rseed;}
int main(){ int bad=0; for(int i=0;i<300000&&bad<8;i++){ union{u64 u;double d;}x; int m=i%6; x.u=rnd(); if(m==1)x.d=(double)(rnd()%1000000)/1000; if(m==2)x.d=(double)rnd()/1e10; if(m==3)x.u&=0x800fffffffffffffULL; if(m==4)x.d=(rnd()%100000)*pow(10,(int)(rnd()%40)-20); if(m==5)x.u=(x.u&0x800fffffffffffffULL)|0x7fe0000000000000ULL; if(x.d-x.d!=0)continue;
 w=ob; we=ob+OB; rt_flt(x.d); *w=0; double y=strtod((char*)ob,0); char sh[64]; for(int p=1;p<=17;p++){snprintf(sh,64,"%.*e",p-1,x.d); if(strtod(sh,0)==x.d)break;} if(fabs(x.d)>=1e-4&&fabs(x.d)<1e15){char q[64];for(int p=1;p<=17;p++){snprintf(q,64,"%.*g",p,x.d);if(strtod(q,0)==x.d){if(strchr(q,'e'))break; if(strcmp(q,(char*)ob)){bad++;printf("closest %s got %s\n",q,ob);}break;}}}
 int nd=0,lead=1,tz=0; for(u8*c=ob;*c;c++)if(*c>='0'&&*c<='9'){if(*c!='0')lead=0; if(!lead){nd++; tz=*c=='0'?tz+1:0;}} nd-=tz; int sd=0; {int z=0; for(char*c=sh;*c&&*c!='e';c++)if(*c>='0'&&*c<='9'){sd++;z=*c=='0'?z+1:0;} sd-=z;} if(y!=x.d||nd>sd){bad++;printf("print %.17g -> %.60s (%d digits, best %d)\n",x.d,ob,nd,sd);}
 static char t[400]; snprintf(t,400,"%.*g",(int)(rnd()%19)+1,x.d); double z=rt_float((u64)t|(u64)strlen(t)<<35,0); if(z!=strtod(t,0)){bad++;printf("parse %s -> %.17g want %.17g\n",t,z,strtod(t,0));}
 int p=rnd()%12; if(fabs(x.d)<1e25){ char f[600]; snprintf(f,600,"%.*f",p,x.d); w=ob; rt_fix(x.d,p,0); *w=0; if(strcmp(f,(char*)ob)){bad++;printf("fixed %.17g .%d -> %s want %s\n",x.d,p,ob,f);} } }
 printf("bad %d\n",bad); }
