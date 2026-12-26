"""builds the download package for Windows from the committed state: python dev/package/windows.py VERSION TARGETDIR"""
import hashlib, io, os, re, shutil, subprocess, sys, tarfile, tempfile, time, zipfile
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); v, out = sys.argv[1:3]; d = tempfile.mkdtemp(); s = d+'/src'; p = f'{d}/mote-{v}'; os.makedirs(out, exist_ok=True)
git = lambda *a: subprocess.run(['git', '-C', R, *a], check=True, capture_output=True).stdout
tarfile.open(fileobj=io.BytesIO(git('archive', 'HEAD'))).extractall(s, filter='data'); os.makedirs(p+'/examples/expected'); os.makedirs(p+'/docs')
for f in ('rt.c', 'lib', 'self', 'SPEC.md', 'LICENSE.md', 'COMMERCIAL.md', 'NOTICE.md', 'docs/GUIDE.md', 'docs/ARCHITECTURE.md'): (shutil.copytree if os.path.isdir(f'{s}/{f}') else shutil.copy)(f'{s}/{f}', f'{p}/{f}')
shutil.copy(s+'/dev/package/WINDOWS.md', p+'/README.md'); shutil.copy(s+'/dev/package/check.mo', p); names = sorted(f[:-3] for f in os.listdir(s+'/dev/pairs') if f.endswith('.mo'))
for n in names: shutil.copy(f'{s}/dev/pairs/{n}.mo', p+'/examples'); shutil.copy(f'{s}/dev/pairs/expected/{n}.txt', p+'/examples/expected')
open(p+'/examples/expected/list.txt', 'w', newline='\n').write('\n'.join(names)+'\n')
def edit(f, *rs):
    t = open(f'{p}/{f}', encoding='utf-8').read()
    for a, b in rs: assert a in t, (f, a); t = t.replace(a, b)
    open(f'{p}/{f}', 'w', encoding='utf-8', newline='\n').write(t)
W = 'https://github.com/program3939/mote/blob/main/'
edit('docs/ARCHITECTURE.md', ('](BENCHMARKS.md', f']({W}docs/BENCHMARKS.md')); edit('NOTICE.md', ('](THIRD_PARTY.md', f']({W}THIRD_PARTY.md'))
for a, _, fs in os.walk(p):                                                      # every link inside the package has to lead somewhere
    for f in fs:
        if f.endswith('.md'):
            for l in re.findall(r'\]\(([^)#]+)', open(f'{a}/{f}', encoding='utf-8').read()): assert '://' in l or os.path.exists(f'{a}/{l}'), (f, l)
# the compiler itself runs on every x86-64 processor; it is built twice, the second time by itself
b = ['--cpu', 'x86-64']; subprocess.run([sys.executable, s+'/mote', 'build', s+'/self/mote.mo', '-o', p+'/mote.exe', *b], check=True)
subprocess.run([p+'/mote.exe', 'build', p+'/self/mote.mo', '-o', d+'/again.exe', *b], check=True); assert open(p+'/mote.exe', 'rb').read() == open(d+'/again.exe', 'rb').read(), 'the compiler does not reproduce itself'
subprocess.run([p+'/mote.exe', 'run', 'check.mo'], cwd=p, check=True)
z = f'{out}/mote-{v}-windows.zip'; t = time.gmtime(int(git('log', '-1', '--format=%ct')))[:6]
with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as f:
    for x in sorted(os.path.relpath(os.path.join(a, n), d).replace('\\', '/') for a, _, fs in os.walk(p) for n in fs): i = zipfile.ZipInfo(x, t); i.compress_type = zipfile.ZIP_DEFLATED; i.external_attr = 0o644 << 16; f.writestr(i, open(f'{d}/{x}', 'rb').read())
shutil.rmtree(d); print(z, os.path.getsize(z), 'bytes, sha256', hashlib.sha256(open(z, 'rb').read()).hexdigest())
