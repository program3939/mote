"""Question 3: program size and memory without the runtime library.  The unchanged benchmark sources are compiled as no_std + no libc
with the linker settings Mote uses; a second version avoids core::fmt.  Also std+musl static for comparison."""
import sys, os, re, subprocess, json, math, importlib.machinery, importlib.util
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A+'/../bench'); import bench; from bench import D, B, ALL, once, exact_rss
l = importlib.machinery.SourceFileLoader('mote', A+'/../mote'); sp = importlib.util.spec_from_loader('mote', l); M = importlib.util.module_from_spec(sp); l.exec_module(M)
T = D+'/nostd-target'; LINK = '-Wl,--omagic,--build-id=none,-z,nognustack,--gc-sections,--strip-all'
def lean(s):
    s = re.sub(r'println!\("\{:\.9\}", (.*)\);', r'{ flt(\1); text("\\n"); }', s); s = re.sub(r'println!\("\{\}", (.*)\);', r'{ num((\1) as i64); text("\\n"); }', s)
    s = s.replace('println!("{w} {c}");', '{ text(w); text(" "); num(*c as i64); text("\\n"); }').replace('println!("Hello, world!");', 'text("Hello, world!\\n");'); return re.sub(r'println!\("\{(\w+)\}"\);', r'{ num(\1 as i64); text("\\n"); }', s)
def gen():
    os.makedirs(A+'/nostd/src/bin', exist_ok=True)
    for n in ALL:
        s = open(f'{B}/rust/{n}.rs').read()
        s = s.replace('use std::collections::HashMap;', 'use self::std::collections::HashMap;').replace('HashMap::new()', 'HashMap::default()'); head = '#![no_std]\n#![no_main]\nextern crate alloc;\ninclude!("../../shim.rs");\n'
        open(f'{A}/nostd/src/bin/{n}.rs', 'w').write(head+s); assert 'println!' not in lean(s), n; open(f'{A}/nostd/src/bin/{n}_lean.rs', 'w').write(head+lean(s))
def cargo(profile):
    rf = ' '.join('-C'+x for x in ['target-cpu=native', 'relocation-model=static', 'linker=clang', 'link-arg=-fuse-ld=lld', 'link-arg=-nostartfiles', 'link-arg=-nostdlib', 'link-arg=-static', 'link-arg='+LINK, 'force-unwind-tables=no'])
    r = subprocess.run(['cargo', 'build', '--features', 'map', '--profile', profile, '--target-dir', T, '--target', 'x86_64-unknown-linux-gnu', '--keep-going'], cwd=A+'/nostd', env=dict(os.environ, RUSTFLAGS=rf), capture_output=True, text=True)
    if r.returncode: print(r.stderr[-3500:])
    return f'{T}/x86_64-unknown-linux-gnu/{profile}'
if __name__ == '__main__':
    gen(); res = {}; dirs = {p: cargo(p) for p in ('release', 'small')}
    print(f'{"":10} size KB: {"std":>7}{"nostd-3":>9}{"lean-3":>8}{"lean-z":>8}{"mote":>7}   | RAM KB: {"std":>7}{"no_std":>8}{"mote":>8}')
    for n in ALL:
        r = {'std': os.path.getsize(f'{D}/{n}.rust'), 'mote': os.path.getsize(f'{D}/{n}.mote')}
        for k, d, x in (('nostd3', dirs['release'], n), ('nostdz', dirs['small'], n), ('lean3', dirs['release'], n+'_lean'), ('leanz', dirs['small'], n+'_lean')):
            f = f'{D}/{n}.{k}'; subprocess.run(['cp', f'{d}/{x}', f], check=True); M.strip_sections(f); r[k] = os.path.getsize(f)
        ex = {'std': f'{D}/{n}.rust', 'no_std': f'{D}/{n}.lean3', 'mote': f'{D}/{n}.mote'}; a, b = (once(ex[k], n) for k in ('no_std', 'mote'))
        if a[3] != b[3]: print(n, 'OUTPUT DIFFERS', a[3][:80])
        r['rss'] = {'std': exact_rss(ex['std'], n), 'no_std': max(a[2], exact_rss(ex['no_std'], n)), 'mote': max(b[2], exact_rss(ex['mote'], n))}; r['t_nostd'], r['t_mote'] = a[0], b[0]; res[n] = r
        print(f'{n:10}          {r["std"]/1024:7.1f}{r["nostd3"]/1024:9.1f}{r["lean3"]/1024:8.1f}{r["leanz"]/1024:8.1f}{r["mote"]/1024:7.1f}   |         '+''.join(f'{r["rss"][k]:8}' for k in ex), flush=True)
    gm = lambda v: math.exp(sum(map(math.log, v))/len(v)); R = res.values()
    print('size vs mote (geomean): ', {k: round(gm([r[k]/r['mote'] for r in R]), 2) for k in ('std', 'nostd3', 'nostdz', 'lean3', 'leanz')}, ' mote smaller than lean-z in', sum(r['mote'] < r['leanz'] for r in R), 'of', len(R))
    print('RAM vs mote (geomean):  ', {k: round(gm([r['rss'][k]/r['rss']['mote'] for r in R]), 2) for k in ('std', 'no_std')}, ' median', {k: round(sorted(r['rss'][k]/r['rss']['mote'] for r in R)[len(R)//2], 2) for k in ('std', 'no_std')})
    json.dump(res, open(A+'/nostd.json', 'w'), indent=1)
