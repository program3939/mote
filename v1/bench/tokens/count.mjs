// token counts of every benchmark in both languages; writes ../tokens.json
import fs from 'fs'; import {T} from './tk.mjs';
const B = new URL('..', import.meta.url).pathname, names = fs.readdirSync(B + 'mote').map(f => f.replace('.mo', ''));
// Rust with all removable whitespace removed (not how anyone writes it, but the lower bound for Rust)
const mini = s => s.split(/("(?:\\.|[^"\\])*")/).map((p, i) => i % 2 ? p : p.replace(/\s+/g, ' ').replace(/ ?([{}()\[\];,:=+\-*\/%<>|&!.?]) ?/g, '$1')).join('').replace(/,([)\]}])/g, '$1').trim();
const read = (d, n, e) => { try { return fs.readFileSync(`${B}${d}/${n}.${e}`, 'utf8').trim() } catch { return null } };
const out = {}, tot = {};
for (const n of names) { const src = {mote: read('mote', n, 'mo'), rust: read('rust', n, 'rs'), tuned: read('rust_tuned', n, 'rs')}; src.mini = mini(src.rust); out[n] = {};
  for (const [k, s] of Object.entries(src)) if (s) { out[n][k] = {}; for (const [t, f] of Object.entries(T)) { out[n][k][t] = f(s); ((tot[k] ??= {})[t] ??= 0); tot[k][t] += out[n][k][t]; } } }
fs.writeFileSync(B + 'tokens.json', JSON.stringify(out, null, 1));
console.log('o200k'.padEnd(10), 'mote rust mini tuned  rust/mote mini/mote');
for (const n of names) { const o = out[n]; console.log(n.padEnd(10), String(o.mote.o200k).padStart(4), String(o.rust.o200k).padStart(4), String(o.mini.o200k).padStart(4), String(o.tuned?.o200k ?? '-').padStart(5), (o.rust.o200k / o.mote.o200k).toFixed(1).padStart(9), (o.mini.o200k / o.mote.o200k).toFixed(1).padStart(9)); }
const gm = (k, t) => Math.exp(names.reduce((a, n) => a + Math.log(out[n][k][t] / out[n].mote[t]), 0) / names.length);
for (const t of Object.keys(T)) console.log(t.padEnd(10), 'total', tot.mote[t], tot.rust[t], tot.mini[t], ' geomean rust/mote', gm('rust', t).toFixed(2), ' minified', gm('mini', t).toFixed(2));
