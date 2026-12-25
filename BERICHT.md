# Mote 2 gegen Rust: Ergebnis

Rust-Seite: unveränderter fremder Originalcode, `opt-level=3`, LTO und `target-cpu=native`. Faktor über 1 heißt, Mote ist besser. Beste Zeit aus 3 bis 5 abwechselnden Läufen, Token mit o200k ohne Kommentare.

## Urteil je Ziel

| Ziel | Erreicht? | Beleg |
|---|---|---|
| Token | **Ja** | 3,2× weniger im Mittel über 18 fremde Aufgaben, bei 17 von 18 weniger; mit fünf Tokenizern fast gleich |
| Programmgröße | **Ja, mit Einschränkung** | 50× kleiner als normales Rust, aber nur 1,7× kleiner als Rust ohne Standardbibliothek (6 Aufgaben) |
| RAM | **Teilweise** | bei 15 von 18 Aufgaben weniger; bei datenreichen Aufgaben gemischt, bis zu 3× mehr |
| Geschwindigkeit | **Nein, nicht allgemein** | erste unabhängige Runde 0,43×, zweite 1,73× (Median 1,07×, ohne den Ausreißer 1,22×) |

Bei Zahlenschleifen, die der Compiler vektorisieren kann, ist Mote klar schneller. Bei gewöhnlichem Code mit Verweisen, Maps und Verzweigungen liegt es etwa gleichauf oder dahinter.

## Zweite Testrunde (unabhängig)

Aufgaben vor dem Öffnen festgelegt, Compiler vorher eingefroren. Alle 8 Aufgaben ließen sich ausdrücken und lieferten dasselbe Ergebnis.

| Aufgabe | Rust ms | Mote ms | Tempo | RAM Rust / Mote (MB) | Größe Rust / Mote (KB) | Token Rust / Mote |
|---|--:|--:|--:|--:|--:|--:|
| Hello World | 1,3 | 0,4 | 3,52× | 1,9 / < 0,3 | 296 / 0,7 | 12 / 5 |
| Editierdistanz | 1248 | 64 | 19,65× | 2,1 / < 0,3 | 306 / 9,5 | 682 / 96 |
| Treap (Suchbaum) | 292 | 324 | 0,90× | 2,1 / 1,3 | 379 / 5,4 | 882 / 240 |
| Fibonacci-Summe | 513 | 452 | 1,14× | 1,9 / < 0,3 | 304 / 2,2 | 208 / 24 |
| Verschachtelte Schleifen | 2122 | 2121 | 1,00× | 2,1 / < 0,3 | 314 / 3,0 | 360 / 48 |
| Münchhausen-Zahlen | 2680 | 3219 | 0,83× | 2,0 / < 0,3 | 435 / 1,8 | 202 / 67 |
| Pi nach Leibniz | 1065 | 708 | 1,50× | 2,0 / < 0,3 | 329 / 4,3 | 172 / 41 |
| Fibonacci 47 | 8351 | 9379 | 0,89× | 1,9 / < 0,3 | 297 / 1,1 | 51 / 25 |
| **Geometrisches Mittel** | | | **1,73×** | | **126× kleiner** | **4,24× weniger** |

- Die Editierdistanz hebt den Mittelwert stark. Ohne sie sind es 1,22×, ohne sie und Hello World 1,02×.
- Editierdistanz: Mote erkennt die Rekurrenz und rechnet sie diagonal mit SIMD, Rust läuft die Zeilen einzeln durch.
- Pi: Mote darf Summen umordnen, Rust nicht. Rusts handgeschriebene SIMD-Fassung (nightly) braucht 713 ms, Mote 708 ms.
- Treap: Die `unsafe`-Fassung von Rust braucht 253 ms, Mote 324 ms.
- Schleifen: Beide Programme enthalten eine Zufallszahl, die Ausgaben unterscheiden sich deshalb.

## Erste Testrunde

Nur die Spalte „unabhängig“ ist ein Beleg. Danach habe ich allgemeine Schwächen behoben und kannte die Aufgaben dabei.

| Aufgabe | Rust ms | Mote ms | Tempo unabhängig | Tempo Endstand | RAM Rust / Mote (MB) | Größe Rust / Mote (KB) | Token Rust / Mote |
|---|--:|--:|--:|--:|--:|--:|--:|
| Damenproblem | 117 | 169 | 0,76× | 0,69× | 1,9 / < 0,3 | 301 / 5,8 | 387 / 187 |
| Matrixprodukt 1500 | 988 | 1246 | 0,88× | 0,79× | 53,5 / 34,3 | 321 / 11,4 | 291 / 48 |
| Sudoku-Löser | 3641 | 3821 | 1,03× | 0,95× | 2,0 / < 0,3 | 310 / 12,6 | 2297 / 1338 |
| Intervall-Überdeckung | 1335 | 1959 | 0,72× | 0,68× | 78,2 / 111,3 | 307 / 11,9 | 1551 / 571 |
| Matrixprodukt 1000 | 713 | 324 | 2,04× | 2,20× | 32,5 / 22,9 | 326 / 13,4 | 541 / 89 |
| Primzahlen mit Trie | 153 | 245 | 0,007× | 0,62× | 77,7 / 159,3 | 327 / 16,3 | 1026 / 360 |
| Base64 | 1286 | 1217 | 0,57× | 1,06× | 2,6 / 0,5 | 347 / 17,5 | 410 / 633 |
| Brainfuck-Interpreter | 1490 | 1899 | 0,31× | 0,78× | 2,2 / < 0,3 | 315 / 9,4 | 994 / 393 |
| JSON, 115 MB | 843 | 615 | 0,40× | 1,37× | 951,8 / 447,4 | 364 / 23,2 | 443 / 154 |
| Ähnliche Beiträge | 29 | 60 | 0,40× | 0,48× | 4,9 / 14,8 | 414 / 33,1 | 826 / 289 |
| **Geometrisches Mittel** | | | **0,43×** | **0,88×** | | **24× kleiner** | **2,59× weniger** |

- Die Primzahlen waren im ersten Test 150× langsamer. Ursache war ein Fehler, den ich kurz vor dem Einfrieren eingebaut hatte.
- Bei „Ähnliche Beiträge“ fehlte meinem Programm anfangs ein Trick des Originals. Im Endstand ist er enthalten.
- Beim Brainfuck-Interpreter lief Rust im unabhängigen Test ohne den Schalter `QUIET`, im Endstand mit. Die Rust-Zeit ist in beiden Fällen etwa gleich.
- JSON ist mit der untypisierten Rust-Fassung verglichen, die wie Mote einen Baum aufbaut. Rusts typisierte Fassung ist etwa 3× schneller als Mote.
- Base64: Rust ruft eine fertige Bibliothek auf, Mote enthält den ganzen Algorithmus. Daher hat Mote dort mehr Token.

## Grenzen und Zielkonflikte

- **Verweise statt eingebetteter Daten.** Listen von Structs liegen in Mote verstreut im Speicher, in Rust hintereinander. Das kostet bei großen Datenmengen Zeit und RAM (Intervall-Überdeckung). Es ist die wichtigste Baustelle für mehr Geschwindigkeit.
- **RAM.** Programme mit wenig Daten sparen vor allem Rusts Grundbedarf von rund 2 MB. Bei drei datenreichen Aufgaben (Intervalle, Primzahlen, Ähnliche Beiträge) braucht Mote mehr.
- **Größe.** Ein Hello World ohne Standardbibliothek ist in Rust mit 300 Byte kleiner als in Mote (672 Byte).
- **Fließkommasummen** können in den letzten Stellen abweichen.
- **Sicherheit.** Zugriff über `nil` stürzt ab. Rust schließt solche Fehler beim Übersetzen aus.
- **Reife.** Der Compiler ist jung. Beim Testen fand ich mehrere stille Speicherfehler. Sie sind behoben, weitere sind möglich.
- **Fehlt ganz:** Threads, Netzwerk, reguläre Ausdrücke, Zufallszahlen. Vier der 18 Aufgaben der ersten Entwicklungssammlung (Regex, HTTP-Server, Koroutinen, secp256k1) sind nicht umgesetzt.
- **RISC-V** funktioniert, aber ohne SIMD und nur im Emulator geprüft.

## Geprüft

- 142 Testprogramme in fünf Konfigurationen, darunter eine, die an jedem Regionsende Speicher aufräumt
- 45 von 45 Referenzausgaben der Entwicklungsaufgaben
- mehrere Hundert zufällige Programme gegen Python, zuletzt ohne Abweichung
- 3,2 Millionen Zahlenumwandlungen gegen die C-Bibliothek, keine falsch

## Codebeispiele

### Fibonacci-Summe (24 Token, Rust 208)

```
f(n)=n<=1?n:f(n-1)+f(n-2)
sum i<arg: f i
```

### Matrixprodukt (48 Token, Rust 291)

```
n=arg
a=[i<n j<n: 1/n/n*(i-j)*(i+j)]
c=[i<n j<n: sum k: a[i,k]*a[k,j]]
c[n//2,n//2]
```

### Editierdistanz aller Paare (96 Token, Rust 682)

```
lev(a,b)=
 d=[i<=len a,j<=len b: i*j?min(d[i-1,j]+1,d[i,j-1]+1,d[i-1,j-1]+(a[i-1]!=b[j-1])):i+j]
 d[-1,-1]
r=[i,a in args,j,b in args,i!=j: lev(a,b)]
"times: {len r}"
"min_distance: {min r}"
```

### CSV auswerten und gruppieren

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

### Suchbaum als Treap (240 Token, Rust 882)

```
struct N x y l r
s=1
new(x)=
 global s
 s=s*48271%2147483647
 N(x,s,nil,nil)
merge(a,b)=
 if not a: return b
 if not b: return a
 if a.y<b.y:
  a.r=merge(a.r,b)
  return a
 b.l=merge(a,b.l)
 b
cut(o,v)=
 if not o: return nil,nil
 if o.x<v:
  a,b=cut(o.r,v)
  o.r=a
  return o,b
 a,b=cut(o.l,v)
 o.l=b
 a,o
split(o,v)=
 a,q=cut(o,v)
 b,c=cut(q,v+1)
 a,b,c
t=nil
c=5
n=0
for i in 1..1000000:
 c=(c*57+43)%10007
 a,b,d=split(t,c)
 if i%3==0:
  if not b: b=new c
 elif i%3==1: b=nil
 elif b: n+=1
 t=merge(merge(a,b),d)
n
```

### Kürzeste Wege mit eigenem Heap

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

## Ausprobieren

Benötigt Linux, Python 3.12+ sowie clang und lld 18.

```
./mote -e 'sum x<10: x*x'
./mote run tests/prog/csv.mo < tests/prog/csv.in
./mote build holdout2/fibonacci.mo -o fib && ./fib 40
```

Die ganze Sprache steht auf einer Seite in `SPEC.md`, die Messregeln in `PROTOCOL.md`.
