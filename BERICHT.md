# Mote gegen Rust: Ergebnis

Rust-Seite: unveränderter fremder Originalcode, `opt-level=3`, LTO und `target-cpu=native`. Faktor über 1 heißt, Mote ist besser. Beste Zeit aus 3 bis 5 abwechselnden Läufen, Token mit o200k ohne Kommentare.

## Urteil je Ziel

Grundlage sind drei unabhängige Testrunden mit zusammen 35 fremden Aufgaben. Der Compiler war jeweils eingefroren, bevor die Aufgaben geöffnet wurden.

| Ziel | Erreicht? | Beleg |
|---|---|---|
| Token | **Ja** | 3,1× weniger im Mittel, bei 34 von 35 Aufgaben weniger |
| Programmgröße | **Ja, mit Einschränkung** | 50× kleiner als normales Rust, aber nur 1,7× kleiner als Rust ohne Standardbibliothek (6 Aufgaben, vor dem Tempo-Umbau) |
| RAM | **Nein, nicht allgemein** | bei 23 von 35 Aufgaben weniger; bei datenreichen Aufgaben oft mehr, in der dritten Runde einmal 6 GB statt 9 MB (inzwischen 119 MB) |
| Geschwindigkeit | **Nein, nicht allgemein** | dritte Runde 1,19× im Mittel, schneller bei 9 von 17; ohne zwei schlecht vergleichbare Aufgaben 0,95× |

Mote ist im Mittel etwa so schnell wie Rust. Bei Zahlenschleifen, die der Compiler vektorisieren kann, beim Sortieren und beim Anlegen vieler kleiner Objekte ist es klar schneller. Bei veränderlichen Structs in großen Listen, bei großen Ganzzahlen und bei Interpreterschleifen liegt es dahinter.

## Dritte Testrunde (unabhängig)

16 Aufgaben aus kostya/LangArena, nach fester Regel gezogen, und die einzige passende Rust-Aufgabe aus lh3/biofast. Alle 17 ließen sich ausdrücken und liefern die offizielle Prüfsumme. „Unabhängig“ ist der eingefrorene Compiler. „Nachher“ ist der heutige Stand, bei dem die Aufgaben bekannt waren, also kein unabhängiger Beleg.

| Aufgabe | Rust ms | Mote ms | Tempo unabhängig | Tempo nachher | RAM Rust / Mote (MB) | RAM nachher | Token Rust / Mote |
|---|--:|--:|--:|--:|--:|--:|--:|
| Matrixprodukt, 16 Threads | 1630 | 248 | 6,58× | 6,13× | 29,5 / 18,5 | 18,5 | 742 / 105 |
| Vorlagen füllen (Regex) | 4639 | 752 | 6,17× | 6,22× | 39,4 / 417 | 85,7 | 946 / 382 |
| FASTQ zählen | 471 | 151 | 3,13× | 2,99× | 2,2 / < 0,3 | < 0,3 | 380 / 113 |
| Sortieren | 470 | 169 | 2,78× | 2,60× | 7,9 / 6,0 | 6,0 | 372 / 75 |
| Binärbäume aus Objekten | 3605 | 1482 | 2,43× | 2,65× | 67,5 / 1154 | 34,1 | 376 / 136 |
| Rechner: Parser | 852 | 368 | 2,31× | 2,11× | 18,4 / 10,5 | 4,9 | 2101 / 882 |
| Rechner: Interpreter | 1101 | 822 | 1,34× | 1,22× | 50,7 / 21,8 | 29,8 | 2742 / 1038 |
| JSON schreiben | 435 | 371 | 1,17× | 1,20× | 13,2 / 132 | 52,6 | 536 / 263 |
| Huffman-Dekodierung | 1090 | 931 | 1,17× | 1,36× | 8,6 / 406 | 25,4 | 1932 / 603 |
| Brainfuck, rekursiv | 1908 | 1917 | 1,00× | 1,00× | 3,5 / 2,6 | 0,8 | 854 / 400 |
| A*-Suche | 1403 | 1541 | 0,91× | 0,94× | 82,2 / 138 | 140 | 1153 / 445 |
| Binärbäume in einer Liste | 562 | 695 | 0,81× | 0,85× | 27,6 / 64,0 | 64,0 | 485 / 180 |
| Neuronales Netz | 1264 | 1727 | 0,73× | 0,74× | 3,8 / < 0,3 | < 0,3 | 1780 / 590 |
| Labyrinth, Breitensuche | 1263 | 2657 | 0,48× | 0,42× | 180 / 980 | 786 | 2042 / 645 |
| Burrows-Wheeler | 539 | 1797 | 0,30× | 0,56× | 7,3 / 19,9 | 27,3 | 1002 / 351 |
| CRC32 bitweise | 334 | 1267 | 0,26× | 0,26× | 4,5 / 1,1 | 1,1 | 482 / 128 |
| LZW-Dekodierung | 587 | 2283 | 0,26× | 1,06× | 8,9 / 5930 | 119 | 1211 / 338 |
| **Geometrisches Mittel** | | | **1,19×** | **1,33×** | | | **3,06× weniger** |
| Median | | | 1,17× | 1,20× | | | 2,85× weniger |

- **Zwei Aufgaben sind nicht gleichwertig.** Mote hat keine regulären Ausdrücke, das Mote-Programm sucht die Klammern direkt. Beim Matrixprodukt startet Rust 16 Threads auf 4 Kernen und darf Summen nicht umordnen, Mote rechnet mit einem Thread und SIMD. Ohne beide sind es 0,95× (Median 1,00×), nachher 1,08× (Median 1,06×).
- CRC32: Der neuere LLVM in Rust erkennt die Bitschleife und ersetzt sie durch eine Tabelle. Mote nutzt LLVM 18, das kann es nicht.
- Labyrinth: Rust legt die Zellen hintereinander ab, Mote hinter Verweisen.
- LZW: Mote gab Texte, die in älteren Listen gespeichert waren, nie wieder frei. Das war der Anlass für den Umbau des Sammlers.
- Beim Nachmessen lief die Maschine für beide Seiten schneller. Vergleichbar sind deshalb nur die Faktoren, nicht die Millisekunden.
- Drei Mote-Programme enthielten anfangs Fehler oder eine Form, die der Compiler nicht versteht. Sie wurden laut Regel berichtigt, der Compiler blieb unverändert.
- Die Programmgröße ist hier nicht vergleichbar, weil das Rust-Programm alle Aufgaben der Sammlung enthält. Mote liegt nachher zwischen 5 und 35 KB je Aufgabe.

## Stand der Geschwindigkeit nach dem Umbau

Diese Zahlen zeigen den Fortschritt. Unabhängig sind sie nicht, denn die Aufgaben waren beim Optimieren bekannt.

| Sammlung | vorher | jetzt |
|---|--:|--:|
| 43 bekannte Aufgaben, Mittel (Median) | 1,48× (1,00×) | 1,83× (1,11×) |
| davon langsamer als Rust (unter 0,97×) | 18 | 11 |
| 30 Alltagsprogramme, beide Fassungen aus diesem Projekt | nicht gemessen | 1,26×, langsamstes 0,86× |

- Die beiden rekursiven Fibonacci-Aufgaben sind nicht enthalten. Mote ist dort 400- bis 800-mal schneller, weil LLVM nach dem Ausrollen doppelte Aufrufe streicht. Das ist ein Sonderfall.
- Nach einem Neustart lief die Maschine schneller. Die Rust-Zeiten für „jetzt“ sind deshalb neu gemessen, immer im Wechsel mit Mote.
- Deutlich langsamer als Rust bleiben: Ziffern von e (0,08×) und Pi (0,62×) wegen der Ganzzahlbibliothek, LRU-Cache (0,62×), Fannkuch (0,69×), Ähnliche Beiträge (0,71×), Intervall-Überdeckung (0,75×) und Brainfuck (0,76×).

**Was sich geändert hat, jeweils allgemein:** Sammler mit zwei Generationen, große Speicherseiten ab 32 MB, Registerkachelung bei Matrizen, kleine unveränderliche Structs als Werte, Schleifen ohne Indexprüfung, Sortieren mit Erkennung vorhandener Ordnung, eigene Funktionen für exp, log und pow, Ausrollen kleiner Rekursionen.

**Preis dafür:** Programme sind im Mittel rund 50 % größer, weil die Laufzeit jetzt auf Tempo übersetzt wird und mehr kann. Mit `--small` sind sie etwa halb so groß oder kleiner.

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

Nur die Spalte „unabhängig“ ist ein Beleg. Danach wurden allgemeine Schwächen behoben, dabei waren die Aufgaben bekannt. „Endstand“ meint den Stand nach dieser Behebung, noch vor dem Tempo-Umbau.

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

- Die Primzahlen waren im ersten Test 150× langsamer. Ursache war ein Fehler, der kurz vor dem Einfrieren in den Compiler gelangt war.
- Bei „Ähnliche Beiträge“ fehlte dem Mote-Programm anfangs ein Trick des Originals. Im Endstand ist er enthalten.
- Beim Brainfuck-Interpreter lief Rust im unabhängigen Test ohne den Schalter `QUIET`, im Endstand mit. Die Rust-Zeit ist in beiden Fällen etwa gleich.
- JSON ist mit der untypisierten Rust-Fassung verglichen, die wie Mote einen Baum aufbaut. Rusts typisierte Fassung ist etwa 3× schneller als Mote. Eines der drei Ergebnisse weicht in der letzten Stelle ab, weil Mote Summen umordnen darf.
- Base64: Rust ruft eine fertige Bibliothek auf, Mote enthält den ganzen Algorithmus. Daher hat Mote dort mehr Token.

## Grenzen und Zielkonflikte

- **Verweise statt eingebetteter Daten.** Listen von Structs liegen in Mote verstreut im Speicher, in Rust hintereinander. Das kostet bei großen Datenmengen Zeit und RAM (Intervall-Überdeckung). Das Labyrinth braucht dadurch 786 MB statt 180 MB. Es ist die wichtigste Baustelle für mehr Geschwindigkeit.
- **RAM.** Programme mit wenig Daten sparen vor allem Rusts Grundbedarf von rund 2 MB. Bei drei datenreichen Aufgaben (Intervalle, Primzahlen, Ähnliche Beiträge) braucht Mote mehr.
- **Größe.** Ein Hello World ohne Standardbibliothek ist in Rust mit 300 Byte kleiner als in Mote (920 Byte, mit `--small` 776 Byte).
- **Fließkommasummen** können in den letzten Stellen abweichen.
- **Sicherheit.** Zugriff über `nil` stürzt ab. Rust schließt solche Fehler beim Übersetzen aus.
- **Reife.** Der Compiler ist jung. Beim Testen traten mehrere stille Speicherfehler auf, der letzte beim Umbau des Sammlers. Sie sind behoben, weitere sind möglich.
- **Fehlt ganz:** Threads, Netzwerk, reguläre Ausdrücke, Zufallszahlen. Vier der 18 Aufgaben der ersten Entwicklungssammlung (Regex, HTTP-Server, Koroutinen, secp256k1) sind nicht umgesetzt.
- **RISC-V** funktioniert, aber ohne SIMD und nur im Emulator geprüft.

## Geprüft

- 156 Testprogramme in sieben Konfigurationen, davon drei, die den Sammler absichtlich ständig auslösen
- 156 Sprachkonstrukte daraufhin, dass jeder Operand genau einmal ausgewertet wird
- 300 Sortierfälle gegen Python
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

Die ganze Sprache steht auf einer Seite in [SPEC.md](SPEC.md), eine Einführung in [docs/ANLEITUNG.md](docs/ANLEITUNG.md). Die Messregeln stehen in [PROTOCOL.md](PROTOCOL.md), das Nachstellen erklärt [docs/MESSEN.md](docs/MESSEN.md).
