# mote - compiler driver
use kernel
USAGE=["","  mote run file.mo [args]      compile and run","  mote build file.mo [-o out]  native executable without libc (.exe on Windows)","  mote -e \"code\" [args]        one-liner","  options: --small  optimise for size   --cpu NAME (default native)   --target TRIPLE   --ir FILE   --asm FILE",""]
SYS=["rt_run","rt_env","rt_has","rt_drop","rt_warn","rt_exepath"]
KERNEL32="AddVectoredExceptionHandler CloseHandle CreateFileW CreateProcessW DeleteFileW ExitProcess GetCommandLineW GetConsoleMode GetEnvironmentVariableW GetExitCodeProcess GetFileAttributesW GetFileType GetModuleFileNameW GetStdHandle MultiByteToWideChar QueryPerformanceCounter QueryPerformanceFrequency ReadConsoleW ReadFile SetConsoleCtrlHandler VirtualAlloc VirtualFree WaitForSingleObject WideCharToMultiByte WriteConsoleW WriteFile"
SELF=exepath()
HOST="\\" in SELF                                                          # running on Windows
EXE=HOST?".exe":""
cutat(f)=
 r=-1
 for i,c in f: if c=='/' or c=='\\' and HOST: r=i
 r
dirof(f)=f[:cutat f+1]
HERE=dirof SELF
TMP=env("TEMP")
if TMP=="": TMP=env("TMP")
if TMP=="" and not HOST: TMP="/tmp"
TMP=(TMP==""?".":TMP)+"/mote-"
TF="{TMP}{bits time:x}"                                                    # prefix of this run's temporary files
while has(TF+".ll"): TF+="x"
DONE=nos()
tmpf(e)=
 DONE.push(TF+e)
 TF+e
clean(but)=
 for f in DONE,f!=but: _=drop(f)
quit(m)=
 clean("")
 fail m
# full path of a program in one of the folders of PATH, or ""
which(n)=
 for d in env("PATH").split(HOST?";":":"):
  f=d+"/"+n+EXE
  if d!="" and has(f): return f
 ""
# on Windows clang is often installed without being in PATH
findcc()=
 c=env("MOTE_CC")
 if c!="":
  if cutat c>=0: return c
  f=which(c.ends(EXE)?c[:len c-len EXE]:c)
  return f==""?c:f
 f=HERE+"llvm/bin/clang"+EXE
 if has(f): return f
 f=which "clang"
 if f!="": return f
 if HOST: for v in ["ProgramW6432","ProgramFiles"]:
  f=env(v)+"/LLVM/bin/clang.exe"
  if has(f): return f
 ""
CC=findcc()
# runs clang or lld, which write their messages themselves
tool(c,what)=
 r=c[0]==""?-1:run(c)
 if r==-1 or r==127 and not HOST: quit((c[0]==""?"clang":c[0])+" not found. "+(HOST?"Install LLVM 18 for Windows (LLVM-18.1.8-win64.exe from https://github.com/llvm/llvm-project/releases/tag/llvmorg-18.1.8)":"Install clang and lld 18")+" or set MOTE_CC to the path of clang")
 if r: quit "{what} failed"
# a file in the temporary folder that is made once; clang and lld put it in place in one step, so several compilers may run at the same time
once(c,f,what)=
 if not has(f): if run(c) and not has(f): quit "{what} failed"
 f
between(t,a)=
 i=t.find(a)
 if i<0: return ""
 i+=len a
 t[i:t.find("\"",i)]
CFLAGS=nos()
RTDEF=nos()                                                                # --rt: further definitions for rt.c, used by the tests
MARCH=nos()
settarget(cpu,triple)=
 global CFLAGS,oTR,oCPU,oFE,oVB,oWIN,oCC,oPR
 c=cpu
 x86=triple=="" or triple.starts("x86")
 if triple!="":
  CFLAGS=["--target="+triple]
  if c=="native": c=triple.starts("x86")?"x86-64":triple.starts("riscv64")?"rv64gc":"generic"
 elif HOST: CFLAGS=["--target=x86_64-pc-windows-msvc"]
 if x86 or triple.starts("riscv"): CFLAGS.push("-march="+c)
 elif c!="native": CFLAGS.push("-mcpu="+c)
 f=tmpf ".c"
 write(f,"int f(void)\{return 1;\}")
 l=tmpf ".l"
 tool([CC]+CFLAGS+["-O1","-S","-emit-llvm",f,"-o",l],"clang")
 t=read l
 oTR=between(t,"target triple = \"")
 oCPU=between(t,"\"target-cpu\"=\"")
 if oCPU=="": oCPU="generic"
 oFE=between(t,"\"target-features\"=\"")
 s=set oFE.replace(","," ")
 oVB="+avx512dq" in s and "+avx512vl" in s?64:"+avx2" in s?32:"+sse2" in s or "+neon" in s?16:0
 oWIN="-windows-" in oTR
 oCC="fastcc"
 if oWIN:
  oCC="x86_64_sysvcc"
  oPR="x86_64_sysvcc "
  if not oTR.starts("x86_64"): quit "on Windows only x86-64 is supported"
  CFLAGS.push("-mno-red-zone")
hash(s)=
 h=1469598103934665603
 for c in s: h=(h^c)*1099511628211
 "{h:x}"
runtime(base,defs)=
 c=base+defs+[oSM?"-Oz":"-O2"]
 src=HERE+"rt.c"
 if not has(src): quit "{src} is missing"
 f=TMP+"rt-"+hash(read(src)+c.join("\n"))+".o"
 once(c+["-c",src,"-o",f],f,"runtime")
# Fixed below 4 GiB: everything there counts as static data, and the arenas from 4 GiB on stay free.  The second run drops what the first
# one has to keep for its optimisation.
winlink(base,lvl,ll,rt,out)=
 lld=dirof(CC)+"lld-link"+EXE
 if cutat CC<0 or not has(lld):
  lld=which "lld-link"
  if lld=="": quit "lld-link not found next to clang or in PATH"
 lib=TMP+"k32-"+hash(KERNEL32)+".lib"
 if not has(lib):
  d=tmpf ".def"
  write(d,"LIBRARY kernel32.dll\nEXPORTS\n"+KERNEL32.replace(" ","\n")+"\n")
  _=once([lld,"/lib","/machine:x64","/def:"+d,"/out:"+lib],lib,"import library")
 nat=runtime([x in base,x!="-flto": x],["-DNATIVE"])
 c=[lld,lib,nat,"/entry:rt_main","/subsystem:console","/nodefaultlib","/base:0x10000000","/fixed","/dynamicbase:no","/highentropyva:no","/largeaddressaware","/stack:8388608","/opt:ref","/opt:icf","/merge:.rdata=.text","/timestamp:0"]
 o=tmpf ".o"
 q=tmpf ".1"
 for e in ["0.0.preopt.bc","0.2.internalize.bc","0.4.opt.bc","0.5.precodegen.bc","resolution.txt","lto.obj"]: _=tmpf(".1."+e)
 tool(base+[lvl,"-mllvm","-slp-max-reg-size=128","-c",ll,"-o",o],"backend")
 tool(c+[o,rt,"/lldsavetemps","/out:"+q,"/opt:lldlto={oSM?2:3}","/mllvm:-slp-max-reg-size=128"]+(oSM?nos():["/mllvm:-align-loops=32"]),"backend")
 tool(c+[q+".lto.obj","/out:"+out],"backend")
le(b,p,n)=
 r=0
 for i<n: r|=b[p+i]<<(8*i)
 r
# Linux: a program needs no section table
striped(f)=
 b=read f
 if b[4]!=2: return
 po=le(b,32,8)
 n=le(b,56,2)
 e=64+56*n
 for i<n: if le(b,po+56*i,4)==1: e=max(e,le(b,po+56*i+8,8)+le(b,po+56*i+32,8))
 write(f,b[:40]+"\0"*8+b[48:58]+"\0"*6+b[64:e])
used(l)=any f in l: f in DECL
build(out0,irout,asm)=
 ir=genrun()
 out=out0
 if oWIN and not (lower out).ends(".exe"): out+=".exe"
 if irout!="": write(irout,ir)
 ll=tmpf ".ll"
 write(ll,ir)
 lvl=oSM?"-Oz":"-O3"
 base=[CC]+CFLAGS+["-flto","-ffreestanding","-fno-builtin","-nostdlib","-fno-asynchronous-unwind-tables","-fno-stack-protector","-fno-strict-aliasing","-w"]
 if asm!="": tool([CC]+CFLAGS+[lvl,"-w","-S",ll,"-o",asm],"backend")
 df=nos()
 if HEAP: df.push("-DHEAP")
 if WINDOW: df.push("-DWINDOW")
 if ONLYW: df.push("-DWORDS")
 if used SYS: df.push("-DSYS")
 if used ["rt_nextint","rt_ints"] and not used ["rt_token","rt_tokens","rt_line","rt_input"]: df.push("-DBLOCK")
 if oSM: df.push("-DSMALL")
 df+=RTDEF
 rt=runtime(base,df)
 if has(out): if not drop(out): quit "cannot write {out}: it is in use or protected"
 if oWIN: winlink(base,lvl,ll,rt,out)
 else:
  # straight-line code is best packed in pairs, loops keep the full width
  tool(base+[lvl,"-static","-fuse-ld=lld","-Wl,--omagic,--build-id=none,-z,nognustack,--gc-sections,--strip-all","-Wl,--defsym=H=0","-Wl,--lto-O{oSM?2:3}","-mllvm","-slp-max-reg-size=128","-Wl,-mllvm,-slp-max-reg-size=128"]+(oSM?nos():["-Wl,-mllvm,-align-loops=32"])+[ll,rt,"-o",out],"backend")
  striped out
 out
start(a)=
 global oSM,PATH,LIB,RTDEF
 if not len a:
  put USAGE.join("\n")
  exit 0
 cmd="run"
 i=0
 if a[0]=="run" or a[0]=="build":
  cmd=a[0]
  i=1
 cpu="native"
 triple=""
 irout=""
 asm=""
 out=""
 name=""
 code=""
 got=0
 rest=nos()
 while i<len a:
  x=a[i]
  i+=1
  if got and cmd=="run" and x!="--ir":
   rest.push(x)
   continue
  if x=="--small":
   oSM=1
   continue
  if x in set "--cpu --target --ir --asm --rt -o -e":
   if i==len a: fail "{x} needs a value"
   y=a[i]
   i+=1
   if x=="--cpu": cpu=y
   elif x=="--target": triple=y
   elif x=="--ir": irout=y
   elif x=="--asm": asm=y
   elif x=="--rt": RTDEF=split(y," ")
   elif x=="-o": out=y
   else:
    code=y
    got=1
  elif not got:
   if not has(x): fail "cannot open {x}: No such file or directory"
   code=text x
   name=x
   got=1
   PATH=dirof x
   PATH=PATH==""?".":PATH[:-1]
  else: rest.push(x)
 if not got: fail "no program given"
 LIB=HERE+"lib"
 if cmd=="build" and out=="":
  if name=="": fail "-e needs -o"
  j=name.find(".",cutat name+1)
  out=name
  while j>=0:
   out=name[:j]
   j=name.find(".",j+1)
  if out==name: out+=".out"
 b=parse code
 infer(b,0)
 if flatten(): infer(b,1)
 settarget(cpu,triple)
 if cmd=="build":
  _=build(out,irout,asm)
  clean("")
 else:
  f=build(tmpf ".exe",irout,asm)
  clean(f)
  r=run([f]+rest)
  clean("")
  exit r
start args
