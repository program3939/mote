# compiles the programs in examples/ and compares their output with the expected one: mote run check.mo
w=has("mote.exe")
good=0
n=0
for l in read("examples/expected/list.txt").split("\n"),l!="":
 n+=1
 put "{l:12} "
 flush()
 e=w?".\\check-tmp.exe":"./check-tmp"
 if run([w?".\\mote.exe":"./mote","build","examples/{l}.mo","-o",e]): "DOES NOT COMPILE"
 else:
  r=run(w?["cmd","/c",e,">","check-tmp.txt"]:["/bin/sh","-c",e+">check-tmp.txt"])
  same=read("check-tmp.txt")==read "examples/expected/{l}.txt"
  if r==0 and same:
   good+=1
   "ok"
  else: "DIFFERENT, exit code {r}"
  _=drop(e)
 _=drop("check-tmp.txt")
"{good} of {n} programs correct"
exit(good<n)
