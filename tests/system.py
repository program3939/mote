"""contact with the operating system: redirection, pipes, line ends, names and arguments outside ASCII, missing files, deep recursion, memory, crashes, and on Windows console and imports"""
import os, re, struct, subprocess, sys, tempfile, threading
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from run import M, CFG, R
W = os.name == 'nt'; D = tempfile.mkdtemp(prefix='mote täst '); BAD = []; N = [0]; LOCK = threading.Lock()
def exe(src, **o):
    with LOCK: N[0] += 1; n = N[0]
    return M.build(src.strip('\n')+'\n', f'{D}/ä {n}', **o)
def go(f, inp=b'', args=(), **k): r = subprocess.run([f, *args], input=inp, capture_output=True, timeout=60, cwd=D, **k); return r.returncode, r.stdout, r.stderr
def eq(name, got, want):
    ok = got == want; print(('ok    ' if ok else 'FAIL  ')+name, *([] if ok else [f'\n  got  {str(got)[:300]}\n  want {str(want)[:300]}']), flush=True)
    if not ok: BAD.append(name)
def files():
    f = exe('s=input\nput s'); data = ''.join(f'line {i} ä€😀\n' for i in range(200000)).encode(); open(D+'/in ü.txt', 'wb').write(data)
    with open(D+'/in ü.txt', 'rb') as i, open(D+'/out ü.txt', 'wb') as o: r = subprocess.run([f], stdin=i, stdout=o).returncode
    eq('redirected files', (r, open(D+'/out ü.txt', 'rb').read() == data), (0, True)); eq('pipes', go(f, data)[1] == data, True)
    with open(os.devnull, 'rb') as i: eq('empty input', subprocess.run([f], stdin=i, capture_output=True).stdout, b'')
    if not W: return
    r, w = os.pipe(); p = subprocess.Popen([f], stdin=r, stdout=subprocess.PIPE); os.close(r); os.write(w, b'ab'); import ctypes, msvcrt; ctypes.windll.kernel32.WriteFile(ctypes.c_void_p(msvcrt.get_osfhandle(w)), b'', 0, ctypes.byref(ctypes.c_ulong()), None); os.write(w, b'cd'); os.close(w); eq('empty message in a pipe is not the end', p.communicate()[0], b'abcd')
def lines():
    f = exe('for l in lines: "<{l}>"'); eq('CR LF', go(f, b'a\r\nb c\r\n\r\nlast')[1], b'<a>\n<b c>\n<>\n<last>\n'); eq('LF', go(f, b'a\nb c\n\nlast\n')[1], b'<a>\n<b c>\n<>\n<last>\n')
    f = exe('a=int line\nb=ints\na,sum b'); eq('numbers with CR LF', go(f, b'5\r\n1 2\r\n3\r\n')[1], b'5 6\n')
def names():
    a = ['ä ö', '', 'x"y', 'C:\\d e\\', '€😀', '\\\\', 'a\\"b', "it's", '*', '%PATH%', '^&|<>']; f = exe('for x in args: "<{x}>"'); eq('arguments', go(f, args=a)[1].decode(), ''.join(f'<{x}>\n' for x in a))
    f = exe('write("grün €😀.txt","süß\\n")\nread "grün €😀.txt"\nn=int line\nb=u8[n]\nsum b'); eq('file names', go(f, b'99\n')[1].decode(), 'süß\n\n0\n'); eq('file content', open(D+'/grün €😀.txt', 'rb').read(), 'süß\n'.encode())
    long = D+'/'+'/'.join(['l'*60]*5); f = exe('write(args[0],"x")\nread args[0]')
    if not W: os.makedirs(long); eq('long path', go(f, args=[long+'/f'])[1], b'x\n')
    r = go(exe('x=1\nread "not there"')); eq('missing file', r, (101, b'', b'error in line 2: cannot open file\n'))
def crash():
    r = go(exe('f(n)=n?1+f(n-1):0\nf 100000')); eq('recursion, 100000 levels', r, (0, b'100000\n', b''))
    r = go(exe('struct T l v\nf(n)=n?T(f(n-1),n):nil\nt=f(int line)\nt.v+t.l.v'), b'60000\n'); eq('recursion with collected data', r, (0, b'119999\n', b''))
    r = go(exe('f(n)=n<0?0:1+f(n+1)*2\nf(len args)')); eq('endless recursion ends the program', r[0] not in (0, 101), True)
    for c in ('native', 'small', 'sse2'): r = go(exe('struct P x\np=nil\nif len args<5: "before"\nif len args>5: p=P 1\np.x', **CFG[c])); eq(f'nil crashes ({c})', r[0] not in (0, 101), True)
    eq('exit code', go(exe('"a"\nexit 7'))[:2], (7, b'a\n')); eq('error code', go(exe('a=[1]\na[len args+1]'))[0], 101)
def memory():
    f = exe('t=0\nfor r<3:\n a=i64[250000000]\n for i in 0..250000000 by 512: a[i]=r+1\n for i in 0..250000000 by 512: t+=a[i]\nt\nb=[]\nfor i<20000000: b+=i\nsum b'); eq('three times 2 GB', go(f), (0, f'{6*((250000000+511)//512)}\n199999990000000\n'.encode(), b''))
    r = go(exe('a=[]\nfor i<100: a+=[u8[1<<32]]\nlen a')); eq('too much memory', (r[0], r[1], b'error' in r[2]), (101, b'', True))
def closed():
    p = subprocess.Popen([exe('i=0\nwhile 1:\n "line {i}"\n i+=1')], stdout=subprocess.PIPE, stderr=subprocess.PIPE); p.stdout.read(100000); p.stdout.close(); eq('reader gone', p.wait(20) != 0, True); eq('no message then', p.stderr.read(), b'')
def pe():
    if not W: return
    for c in ('native', 'small'):
        b = open(exe('"hi"\nwrite("x.txt",input)\nread "x.txt"', **CFG[c]), 'rb').read(); eq(f'only kernel32.dll is needed ({c})', set(x.lower() for x in re.findall(rb'[\w.-]+\.dll', b, re.I)), {b'kernel32.dll'})
CON = r'''
import ctypes, subprocess, sys, time; from ctypes import wintypes as wt; K = ctypes.WinDLL('kernel32'); f, out = sys.argv[1:]
class Key(ctypes.Structure): _fields_ = [('type', wt.WORD), ('pad', wt.WORD), ('down', wt.BOOL), ('rep', wt.WORD), ('vk', wt.WORD), ('sc', wt.WORD), ('ch', wt.WCHAR), ('st', wt.DWORD)]
class SBI(ctypes.Structure): _fields_ = [('size', wt._COORD), ('cur', wt._COORD), ('at', wt.WORD), ('win', wt.SMALL_RECT), ('max', wt._COORD)]
O = lambda n: K.CreateFileW(n, 0xC0000000, 3, None, 3, 0, None); K.CreateFileW.restype = wt.HANDLE; i, o = O('CONIN$'), O('CONOUT$'); cp = K.GetConsoleOutputCP(), K.GetConsoleCP()
p = subprocess.Popen([f]); time.sleep(.3)
for c in 'müde €\r12\r\x1a\r':
    for d in (1, 0): k = Key(1, 0, d, 1, 13 if c == '\r' else 0, 0, c, 8 if c == '\x1a' else 0); K.WriteConsoleInputW(wt.HANDLE(i), ctypes.byref(k), 1, ctypes.byref(wt.DWORD()))
r = p.wait(15); s = SBI(); K.GetConsoleScreenBufferInfo(wt.HANDLE(o), ctypes.byref(s)); n = s.size.X*s.cur.Y; b = ctypes.create_unicode_buffer(n+1); K.ReadConsoleOutputCharacterW(wt.HANDLE(o), b, n, wt._COORD(0, 0), ctypes.byref(wt.DWORD())); t = b.value
open(out, 'w', encoding='utf-8').write(f"{r} {cp == (K.GetConsoleOutputCP(), K.GetConsoleCP())}\n"+'\n'.join(t[j:j+s.size.X].rstrip() for j in range(0, len(t), s.size.X)))
'''
def console():
    if not W: return
    f = exe('put "name? "\ns=line\n"<{s}> {len s} größer"\nfor l in lines: 2*int l'); open(D+'/con.py', 'w', encoding='utf-8').write(CON); si = subprocess.STARTUPINFO(dwFlags=1, wShowWindow=0)
    subprocess.run([sys.executable, D+'/con.py', f, D+'/con.txt'], creationflags=16, startupinfo=si, timeout=30); g = open(D+'/con.txt', encoding='utf-8').read(); eq('console code page unchanged, normal end', g.split('\n')[0], '0 True'); eq('keyboard and screen', '<müde €> 9 größer' in g and 'name? müde €' in g and '\n24\n' in g, True)
def driver():
    m = [os.environ['MOTE']] if 'MOTE' in os.environ else [sys.executable, R+'/mote']; run = lambda *a, **k: subprocess.run(m+list(a), capture_output=True, cwd=D, **k); r = run('-e', 'x="a<b>"\n"{x} ä%^!"', 'arg'); eq('mote -e', r.stdout.decode(), 'a<b> ä%^!\n')
    open(D+'/prög ram.mo', 'wb').write(b'\xef\xbb\xbf"ok {args[0]}"\r\nexit 3\r\n'); r = run('run', 'prög ram.mo', 'ü 1'); eq('mote run, exit code, BOM and CR LF in the source', (r.returncode, r.stdout.decode()), (3, 'ok ü 1\n')); r = run('build', 'prög ram.mo'); eq('mote build', (r.returncode, os.path.exists(D+'/prög ram'+'.exe'*W)), (0, True))
    r = run('build', 'none.mo'); eq('missing source', (r.returncode, r.stderr.startswith(b'mote: cannot open none.mo')), (1, True)); r = run('-e', 'x='); eq('compile error', (r.returncode, r.stderr[:12]), (1, b'mote: line 1')); r = run('-e', '1', env={**os.environ, 'MOTE_CC': D+'/no clang'}); eq('missing clang', (r.returncode, b'LLVM' in r.stderr or b'clang' in r.stderr), (1, True))
if __name__ == '__main__':
    from concurrent.futures import ThreadPoolExecutor
    P = [files, lines, names, crash, closed, pe, console, driver]
    def safe(f):
        try: f()
        except Exception as e: eq(f.__name__, repr(e), '')
    with ThreadPoolExecutor(4) as p: list(p.map(safe, P))
    if '-m' not in sys.argv: safe(memory)
    print(f'{len(BAD)} failures'); sys.exit(bool(BAD))
