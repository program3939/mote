"""every construct evaluates its operands exactly once: f() counts its calls"""
import subprocess, sys, os, tempfile
S = tempfile.mkdtemp(); M = [os.environ['MOTE']] if 'MOTE' in os.environ else [sys.executable, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/mote']; pre='n=0\nf()=\n global n\n n+=1\n n\ng()=\n global n\n n+=1\n [5,6,7,8]\nh()=\n global n\n n+=1\n "a,b"\na=[1,2,3,4,5,6]\nm={}\n'
C={'[j<f(): 7]':1,'[i<f() j<f(): 1]':2,'[i in f()..9: i]':1,'[i in 0..9 by f(): i]':1,'sum j<f(): j':1,'max(j<=f(): j)':1,'count j<9,j<f(): 1':9,'[x in g(): x]':1,'[i,x in g(): x]':1,'sum x in g(): x':1,'sum g()':1,'sort x in g(): x':1,'sort g()':1,'0<=f()<5':1,'0<f() and f()<9':2,'a[f()]':1,'a[f():f()+2]':2,'min(f(),f(),3)':2,'max(f(),2)':1,'f()?1:2':1,'f()**2':1,'f()**3':1,'f()**-2':1,'f()//2':1,'f()%3':1,'7//f()':1,'-7%f()':1,'abs f()':1,'"{f()} {f():x}"':2,'u8[f()]':1,'[0]*f()':1,'[f()]*3':1,'len g()':1,'rev g()':1,'g()[f()]':2,'f() in g()':2,'h().split(",")':1,'h()[0:f()]':2,'"x"*f()':1,'(f(),f())':2,'{f():f()}':2,'any(j<f(): j>5)':1,'argmax g()':1,'argmax j<f(): j':1,'copy g()':1,'g()+g()':2,'[[i<f(): i]]':1,'tally g()':1,'int(h()=="x")':1,'h()<"b"':1,'g()[-1]':1,'g()[1:]':1,'sum(i<f(): i*2)':1,'f()&1':1,'f()<<f()':2,'f()/2':1,'sqrt f()':1,'floor(f()/2)':1}
A={'a[f()]+=1':1,'a[f()]=f()':2,'m[f()]+=1':1,'m[f()]=2':1,'a+=f()':1,'a+=g()':1,'a.push(f())':1,'x,y=f(),f()':2,'swap(a,f(),f())':2,'x=y=f()':1,'for i<f(): 0==1':1,'for x in g(): 0==1':1,'for i in f()..9 by f(): 0==1':2,'a.insert(f(),f())':2,'k={}\nk[f()].push(f())':2,'a[f()]*=f()':2,'_=f()':1,'x=5\nx-=f()':1,'x=f()?f():0':2,'_=pop g()':1}
def one(j):
    opt,k,c,n=j; s=pre+('n=0\nq=%s\nn\n'%k if k in C else 'n=0\n%s\n"{n}"\n'%k); f=f'{S}/on{n}.mo'; open(f,'w').write(s); r=subprocess.run(M+['run']+opt+[f],capture_output=True,text=True); g=r.stdout.strip().split('\n')[-1]
    if g!=str(c): print(opt,k,'got',g[:40],'want',c,r.stderr.strip()[-90:])
    return g!=str(c)
from multiprocessing.pool import ThreadPool
J=[(opt,k,c) for opt in ([],['--small']) for k,c in [*C.items()]+[*A.items()]]; bad=sum(ThreadPool(os.cpu_count()).map(one,[(*j,n) for n,j in enumerate(J)]))
print(f'{len(J)-bad}/{len(J)} constructs evaluate once'); sys.exit(bad > 0)
