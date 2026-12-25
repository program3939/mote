# Mote 2: Zwischenstand

Zehn fremde Aufgaben, Rust-Seite ist der fremde Originalcode (`opt-level=3`, LTO, `target-cpu=native`). Faktor über 1 heißt: Mote ist besser.

- **Erster Test:** Compiler war eingefroren, bevor ich die Aufgaben geöffnet habe. Nur diese Spalte ist ein unabhängiger Beleg.
- **Nach Korrekturen:** Danach habe ich allgemeine Schwächen im Compiler behoben. Ich kannte die Aufgaben da schon.

| Aufgabe | Rust ms | Mote ms | Tempo erster Test | Tempo nach Korrekturen | RAM Rust / Mote (MB) | Größe Rust / Mote (KB) | Token Rust / Mote |
|---|--:|--:|--:|--:|--:|--:|--:|
| Damenproblem (plb2) | 117 | 132 | 0,76× | 0,89× | 1,9 / < 0,3 | 301 / 5,1 | 387 / 187 |
| Matrixprodukt 1500 (plb2) | 1003 | 1166 | 0,88× | 0,86× | 53,6 / 34,3 | 321 / 10,8 | 291 / 48 |
| Sudoku-Löser (plb2) | 3623 | 3676 | 1,03× | 0,99× | 2,1 / < 0,3 | 310 / 11,7 | 2297 / 1340 |
| Intervall-Überdeckung (plb2) | 1366 | 1960 | 0,72× | 0,70× | 78,2 / 111,3 | 307 / 11,3 | 1551 / 571 |
| Matrixprodukt 1000 (kostya) | 742 | 344 | 2,04× | 2,16× | 32,6 / 22,9 | 326 / 12,6 | 541 / 89 |
| Primzahlen mit Trie (kostya) | 162 | 243 | 0,007× | 0,67× | 77,7 / 159,3 | 327 / 15,1 | 1026 / 360 |
| Base64 (kostya) | 1232 | 1125 | 0,57× | 1,10× | 2,6 / 0,5 | 347 / 16,4 | 410 / 633 |
| Brainfuck-Interpreter (kostya) | 1521 | 2018 | 0,31× | 0,75× | 2,1 / < 0,3 | 315 / 8,6 | 994 / 393 |
| JSON, 115 MB (kostya) | 866 | 667 | 0,40× | 1,30× | 951,7 / 447,4 | 364 / 22,0 | 443 / 154 |
| Ähnliche Beiträge (related_post_gen) | 31 | 59 | 0,40× | 0,53× | 4,9 / 14,8 | 414 / 31,2 | 826 / 249 |
| **Geometrisches Mittel** | | | **0,43×** | **0,92×** | | **26× kleiner** | **2,63× weniger** |

Anmerkungen:
- Bei `related` fehlte meinem Mote-Programm in beiden Spalten ein Trick des Rust-Originals (Blöcke überspringen). Das ist inzwischen nachgetragen, hier aber noch nicht enthalten.
- Der Größenvorteil kommt vor allem daher, dass Rust seine Standardbibliothek mitbringt. Gegen Rust ohne Standardbibliothek war Mote auf den 17 Entwicklungsaufgaben im Mittel 2,1× kleiner, mit `--small` 3,0×.
- RAM unter 0,3 MB liegt unter der Auflösung der Messung.

# Codebeispiele

## Matrixprodukt (48 gegen 291 Token)

Mote:

```
n=arg
a=[i<n j<n: 1/n/n*(i-j)*(i+j)]
c=[i<n j<n: sum k: a[i,k]*a[k,j]]
c[n//2,n//2]
```

Rust (Original aus plb2):

```rust
fn matgen(n: usize) -> Vec<Vec<f64>> {
	let mut a = vec![vec![0f64; n]; n];
	let tmp = 1.0 / (n as f64) / (n as f64);
	for i in 0..n {
		for j in 0..n {
			let ii = i as i64;
			let jj = j as i64;
			a[i][j] = tmp * ((ii - jj) as f64) * ((ii + jj) as f64);
		}
	}
	return a;
}

fn matmul(n: usize, a: Vec<Vec<f64>>, b: Vec<Vec<f64>>) -> Vec<Vec<f64>> {
	let mut c = vec![vec![0f64; n]; n];
	for (ai, ci) in a.iter().zip(&mut c) {
		for (&aik, bk) in ai.iter().zip(&b) {
			for (cij, &bkj) in ci.iter_mut().zip(bk) {
				*cij += aik * bkj;
			}
		}
	}
	return c;
}

fn main() {
	let n = 1500;
	let a = matgen(n);
	let b = matgen(n);
	let c = matmul(n, a, b);
	println!("{}", c[n>>1][n>>1]);
}
```

## Editierdistanz zweier Eingabezeilen

```
a,b=lines
d=[i<=len a,j<=len b: i*j?min(d[i-1,j]+1,d[i,j-1]+1,d[i-1,j-1]+(a[i-1]!=b[j-1])):i+j]
d[-1,-1]
```

## Kürzeste Wege (Dijkstra) mit eigenem Heap

```
struct E d v
less(a,b)=a.d<b.d or a.d==b.d and a.v<b.v
up(h,x)=
 h.push(x)
 i=len h-1
 while i>0 and less(h[i],h[(i-1)//2]):
  swap(h,i,(i-1)//2)
  i=(i-1)//2
down(h)=
 r=h[0]
 x=pop h
 if len h:
  h[0]=x
  i=0
  while 1:
   c=2*i+1
   if c>=len h: break
   if c+1<len h and less(h[c+1],h[c]): c+=1
   if not less(h[c],h[i]): break
   swap(h,i,c)
   i=c
 r
n=2000
g=[i<n: []]
x=7
for i<n*5:
 x=(x*1103515245+12345)%2147483648
 a=x%n
 x=(x*1103515245+12345)%2147483648
 b=x%n
 g[a].push(E(1+x//n%100,b))
dist=[inf]*n
dist[0]=0.
h=[]
up(h,E(0,0))
while len h:
 e=down h
 if e.d>dist[e.v]: continue
 for q in g[e.v]:
  if e.d+q.d<dist[q.v]:
   dist[q.v]=e.d+q.d
   up(h,E(e.d+q.d,q.v))
count(i<n: dist[i]<inf),sum(i<n,dist[i]<inf: dist[i]),max(i<n,dist[i]<inf: dist[i])
```

## CSV auswerten und gruppieren

```
struct R name dept pay
rows=[]
for i,l in lines:
 if i==0 or not len l: continue
 f=l.split(",")
 rows.push(R(f[0].trim(),f[1].trim(),float f[2]))
by={}
for r in rows: by[r.dept].push(r)
for d in sort keys by:
 q=by[d]
 m=sum(r in q: r.pay)/len q
 top=sort r in q: -r.pay
 "{d:10}|{len q:3}|{m:10.2}|{top[0].name}"
"total {sum(r in rows: r.pay):.1}"
[r in rows,r.pay>50: r.name].join("+")
```

## Binärer Suchbaum mit Löschen

```
struct N k l r
ins(t,k)=
 if t==nil: return N(k,nil,nil)
 if k<t.k: t.l=ins(t.l,k)
 elif k>t.k: t.r=ins(t.r,k)
 t
rem(t,k)=
 if not t: return nil
 if k<t.k: t.l=rem(t.l,k)
 elif k>t.k: t.r=rem(t.r,k)
 elif not t.l: return t.r
 elif not t.r: return t.l
 else:
  m=t.r
  while m.l: m=m.l
  t.k=m.k
  t.r=rem(t.r,m.k)
 t
depth(t)=t?1+max(depth t.l,depth t.r):0
inorder(t,o)=
 if t:
  inorder(t.l,o)
  o+=t.k
  inorder(t.r,o)
t=nil
x=1
for i<3000:
 x=x*16807%2147483647
 if x%3: t=ins(t,x%500)
 else: t=rem(t,x%500)
o=[]
inorder(t,o)
len o,sum o,depth t
o[:12]
```

## Damenproblem, iterativ

```
solve(n)=
 a=[-1]*n
 l,c,r=[0]*n,[0]*n,[0]*n
 m=k=0
 f=(1<<n)-1
 while 1:
  y=(l[k]|c[k]|r[k])&f
  if (y^f)>>a[k]+1:
   i=a[k]+1
   while i<n and y&1<<i: i+=1
   if k<n-1:
    z=1<<i
    a[k]=i
    k+=1
    l[k]=(l[k-1]|z)<<1
    c[k]=c[k-1]|z
    r[k]=(r[k-1]|z)>>1
    continue
   m+=1
  else: a[k]=-1
  if k==0: return m
  k-=1
solve arg
```

## Selbst ausprobieren

Benötigt Linux, Python 3.12+ sowie clang und lld 18.

```
./mote -e 'sum x<10: x*x'
./mote run tests/prog/csv.mo < tests/prog/csv.in
./mote build holdout/nqueen.mo -o nqueen && ./nqueen 12
```

Die ganze Sprache steht auf einer Seite in `SPEC.md`.
