# Anleitung zur Sprache Mote

Diese Anleitung führt Schritt für Schritt durch die Sprache. Die knappe, vollständige Fassung steht in [SPEC.md](../SPEC.md). Alle Beispiele werden von `tests/docs.py` übersetzt, ausgeführt und mit der gezeigten Ausgabe verglichen.

Inhalt:

1. [Grundregeln](#1-grundregeln)
2. [Ausgabe und Formatierung](#2-ausgabe-und-formatierung)
3. [Zahlen und Rechenzeichen](#3-zahlen-und-rechenzeichen)
4. [Funktionen](#4-funktionen)
5. [Verzweigungen und Schleifen](#5-verzweigungen-und-schleifen)
6. [Generatoren und Quantoren](#6-generatoren-und-quantoren)
7. [Listen und Matrizen](#7-listen-und-matrizen)
8. [Tabellen aus Rekurrenzen](#8-tabellen-aus-rekurrenzen)
9. [Zeichenketten](#9-zeichenketten)
10. [Maps](#10-maps)
11. [Structs](#11-structs)
12. [Eingabe und Dateien](#12-eingabe-und-dateien)
13. [Module](#13-module)
14. [Fehler und Laufzeitverhalten](#14-fehler-und-laufzeitverhalten)
15. [Hinweise für schnelle Programme](#15-hinweise-für-schnelle-programme)

## 1. Grundregeln

- Ein Programm ist eine Datei mit der Endung `.mo`. Es läuft von oben nach unten, eine `main`-Funktion gibt es nicht.
- Blöcke entstehen durch Einrückung. Ein Leerzeichen genügt.
- `#` leitet einen Kommentar ein.
- Variablen und Typen werden nicht deklariert. Der Compiler leitet alle Typen aus dem gesamten Programm ab. Passen zwei Verwendungen nicht zusammen, ist das ein Fehler beim Übersetzen.

```mote
# Summe der Quadrate
n=10
s=0
for i<n: s+=i*i
s
```
```ausgabe
285
```

Dasselbe als Ausdruck:

```mote
sum i<10: i*i
```
```ausgabe
285
```

## 2. Ausgabe und Formatierung

Ein Ausdruck, der allein als Anweisung steht, gibt sich selbst mit Zeilenumbruch aus. Mehrere Werte trennt man mit Komma, sie erscheinen mit Leerzeichen dazwischen.

```mote
x=7
x
x,x*x,x/2
[1,2,3]
```
```ausgabe
7
7 49 3.5
1 2 3
```

In Zeichenketten wertet `{...}` einen Ausdruck aus. Nach einem Doppelpunkt folgt das Format.

```mote
v=3.14159
n=42
"v={v:.2} breit={v:8.2}|"
"{n:6}|{n:06}|{n:x}"
z="Zitat"
"{z:q} und {{geschweifte Klammern}}"
```
```ausgabe
v=3.14 breit=    3.14|
    42|000042|2a
"Zitat" und {geschweifte Klammern}
```

| Format | Bedeutung |
|---|---|
| `:8` | Mindestbreite 8 |
| `:04` | Breite 4, mit Nullen aufgefüllt |
| `:.3` | drei Nachkommastellen |
| `:10.2` | Breite 10, zwei Nachkommastellen |
| `:x` | hexadezimal |
| `:q` | als JSON-Zeichenkette mit Anführungszeichen |

`put e` gibt ohne Zeilenumbruch aus. `_=f(x)` ruft eine Funktion auf und verwirft das Ergebnis.

```mote
f(x)=
 put "berechne "
 x+1
_=f(1)
f 2
```
```ausgabe
berechne berechne 3
```

## 3. Zahlen und Rechenzeichen

Es gibt ganze Zahlen mit 64 Bit, die bei Überlauf umlaufen, und Fließkommazahlen mit 64 Bit.

| Zeichen | Bedeutung |
|---|---|
| `+ - *` | wie üblich |
| `/` | Division, Ergebnis immer Fließkomma |
| `//` `%` | ganzzahlige Division und Rest, abgerundet wie in Python |
| `**` | Potenz |
| `& \| ^ << >>` | Bitoperationen, `>>` erhält das Vorzeichen |
| `>>>` | logische Verschiebung nach rechts |
| `== != < <= > >=` | Vergleiche, auch verkettet: `0<=x<n` |
| `and or not` | logische Verknüpfung |

```mote
7/2,7//2,-7//2,-7%3
2**10,2.**.5
1<<40,-8>>1,-1>>>60
'a','a'+1,chr('a'+1)
int "42",float "2.5",int 3.9
int("abc",-1)
```
```ausgabe
3.5 3 -4 2
1024 1.4142135623730951
1099511627776 -4 15
97 98 b
42 2.5 3
-1
```

Ein Zeichen in einfachen Anführungszeichen ist eine ganze Zahl. `int` und `float` wandeln Text um; ist der Text keine Zahl, bricht das Programm mit einer Fehlermeldung ab. Das zweite Argument von `int` ist ein Ersatzwert für diesen Fall. Mathematische Funktionen: `abs floor ceil sqrt exp log sin cos tan atan atan2 min max ones`, dazu die Konstanten `inf` und `pi`. `ones` zählt gesetzte Bits.

## 4. Funktionen

Eine einzeilige Funktion schreibt man als Gleichung. Bei einem eingerückten Block ist der letzte Ausdruck der Rückgabewert, `return` geht ebenfalls.

```mote
quad(x)=x*x
collatz(n)=
 c=0
 while n>1:
  n=n%2?3*n+1:n//2
  c+=1
 c
teile(a,b)=
 return a//b,a%b
quad 9
collatz 27
q,r=teile(17,5)
"{q} Rest {r}"
```
```ausgabe
81
111
3 Rest 2
```

- Bei genau einem Argument sind die Klammern entbehrlich: `quad 9`, `len a`, `sqrt x`.
- `a.f(x)` ist gleichbedeutend mit `f(a,x)`.
- Eine Zuweisung in einer Funktion erzeugt eine lokale Variable. Wer eine globale ändern will, schreibt `global name`.
- Funktionen sind ohne weitere Angaben generisch, denn für jede Kombination von Argumenttypen entsteht eine eigene Fassung.

```mote
erste(a,n)=a[:n]
erste([5,6,7],2)
erste("hallo",2)
```
```ausgabe
5 6
ha
```

## 5. Verzweigungen und Schleifen

```mote
for i in 1..=6:
 if i%2==0: continue
 elif i==5: break
 else: "{i} ist ungerade"
x=5
x>3?"gross":"klein"
```
```ausgabe
1 ist ungerade
3 ist ungerade
gross
```

`while bedingung:` arbeitet wie üblich. Zählschleifen verwenden Generatoren.

## 6. Generatoren und Quantoren

Ein Generator beschreibt, welche Werte eine Variable durchläuft. Generatoren stehen in `for`, in Listen und in Quantoren.

| Schreibweise | Werte |
|---|---|
| `i<n` | 0 bis n-1 |
| `i<=n` | 0 bis n |
| `i in a..b` | a bis b-1 |
| `i in a..=b` | a bis b |
| `i in a..b by s` | mit Schrittweite s |
| `x in liste` | Elemente |
| `i,x in liste` | Index und Element |
| `k,v in map` | Schlüssel und Wert |
| `i` | der Bereich ergibt sich aus einem Zugriff `a[i]` |

Mehrere Generatoren und Bedingungen verbindet man mit Komma. Der rechte läuft am schnellsten.

```mote
for a<20,b<a,c in 1..b,c*c+b*b==a*a: c,b,a
```
```ausgabe
3 4 5
6 8 10
5 12 13
9 12 15
8 15 17
```

Quantoren fassen zusammen: `sum prod min max count any all argmax argmin`.

```mote
a=[3,1,4,1,5,9,2,6]
sum a
max(x in a: x*x)
count x in a,x>2
any x in a: x==9
all x in a: x>0
argmax i: a[i]
sum i: a[i]*i
```
```ausgabe
31
81
5
1
1
5
131
```

`sort GENERATOREN: schlüssel` liefert die Elemente nach dem Schlüssel geordnet. Ein Minus davor sortiert absteigend, ein Tupel in Klammern sortiert nach mehreren Schlüsseln. Die Sortierung ist stabil.

```mote
w=["birne","apfel","fig","kiwi","kaki"]
sort w
sort x in w: (len x,x)
sort x in w: -len x
```
```ausgabe
apfel birne fig kaki kiwi
fig kaki kiwi apfel birne
birne apfel kiwi kaki fig
```

## 7. Listen und Matrizen

```mote
a=[1,2,3]
a.push(4)
a+=[5,6]
a[0]=10
a,len a,a[-1]
a[1:3]
pop a
x=pop a
x
a.insert(1,99)
a.swap(0,2)
a
rev a
3 in a,7 in a
[0]*5
```
```ausgabe
10 2 3 4 5 6 6 6
2 3
5
2 99 10 3 4
4 3 10 99 2
1 0
0 0 0 0 0
```

Als Anweisung gibt `pop` nichts aus, erst über eine Variable sieht man den entfernten Wert. Listen, Maps und Structs sind Verweise. `b=a` erzeugt keine Kopie, dafür gibt es `copy a`.

Eine Liste aus einem Generator schreibt man in eckigen Klammern. Zwei Bereiche ergeben eine Matrix, auf die man mit `m[i,j]` zugreift.

```mote
[i<6: i*i]
[x in [5,-2,7,-1],x>0: x*10]
m=[i<3 j<3: i==j?1:i+j]
for i<3: [j<3: m[i,j]]
sum i<3: m[i,i]
```
```ausgabe
0 1 4 9 16 25
50 70
1 1 2
1 1 3
2 3 1
3
```

Listen mit festem, platzsparendem Zahlentyp entstehen mit `u8[n] u16[n] u32[n] i32[n] i64[n] f32[n] f64[n]`. Sie sind mit Nullen gefüllt.

```mote
n=100
s=u8[n+1]
for i in 2..=n:
 if s[i]: continue
 for j in i*i..=n by i: s[j]=1
count i in 2..=n: not s[i]
```
```ausgabe
25
```

## 8. Tabellen aus Rekurrenzen

Wird eine Liste oder Matrix einem neuen Namen zugewiesen, darf ihr Rumpf auf bereits berechnete Elemente desselben Namens zugreifen. Dynamische Programmierung passt dadurch oft in eine Zeile.

```mote
f=[i<15: i<2?i:f[i-1]+f[i-2]]
f
a="kitten"
b="sitting"
d=[i<=len a,j<=len b: i*j?min(d[i-1,j]+1,d[i,j-1]+1,d[i-1,j-1]+(a[i-1]!=b[j-1])):i+j]
d[-1,-1]
```
```ausgabe
0 1 1 2 3 5 8 13 21 34 55 89 144 233 377
3
```

Der Compiler erkennt solche Abhängigkeiten. Die Editierdistanz rechnet er entlang der Diagonalen mit SIMD-Befehlen.

## 9. Zeichenketten

Zeichenketten sind unveränderliche Bytefolgen. `s[i]` ist eine ganze Zahl, `s[i:j]` eine Zeichenkette.

```mote
s="  Hallo Welt  "
t=trim s
t,len t,t[0]
upper t,lower t
t.replace("Welt","Mote")
t.find("Welt"),t.find("xyz")
t.split(" ")
["a","b","c"].join("-")
t.starts("Ha"),t.ends("lt"),"o W" in t
x=""
for i<5: x+=str i
x
```
```ausgabe
Hallo Welt 10 72
HALLO WELT hallo welt
Hallo Mote
6 -1
Hallo Welt
a-b-c
1 1 1
01234
```

Wiederholtes Anhängen mit `+=` kostet insgesamt nur linearen Aufwand.

## 10. Maps

Schlüssel dürfen ganze Zahlen, Fließkommazahlen, Zeichenketten oder Tupel sein. Ein fehlender Schlüssel liest sich als null oder leer, deshalb entfällt das Anlegen von Einträgen.

```mote
m={"rot":3,"blau":5}
m["rot"]+=1
m["gelb"]+=1
"gelb" in m,"weiss" in m,m["weiss"]
for k in sort keys m: "{k:5} {m[k]}"
del(m,"blau")
len m,get(m,"blau",-1)
g={}
for w in ["apfel","ast","birne"]: g[w[0]]+=[w]
g['a']
p={}
p[2,3]=7
p[2,3]
c=tally [1,1,2,3,3,3]
c[3]
```
```ausgabe
1 0 0
blau  5
gelb  1
rot   4
2 -1
apfel ast
7
3
```

Die Reihenfolge beim Durchlaufen ist nicht festgelegt. Wer eine feste Reihenfolge braucht, schreibt `sort keys m`.

## 11. Structs

```mote
struct P x y
struct K wert naechster
p=P(1,2)
p.x+=10
p.x,p.y
l=nil
for i<4: l=K(i,l)
s=0
while l:
 s+=l.wert
 l=l.naechster
s
```
```ausgabe
11 2
6
```

Fehlende Felder sind null, der leere Verweis heißt `nil`. Rechenzeichen lassen sich über Funktionsnamen festlegen: `add sub mul div mod pow cmp str int`.

```mote
struct V x y
V_add(a,b)=V(a.x+b.x,a.y+b.y)
V_str(a)="<{a.x} {a.y}>"
v=V(1,2)+V(3,4)
v
```
```ausgabe
<4 6>
```

Ein kleiner Struct, dessen Felder nie geändert und der nie mit `nil` verglichen wird, liegt als Wert im Speicher und nicht hinter einem Verweis. Das entscheidet der Compiler selbst.

## 12. Eingabe und Dateien

| Name | Bedeutung |
|---|---|
| `arg` | erstes Argument als ganze Zahl |
| `args` | alle Argumente als Zeichenketten |
| `line` | nächste Zeile der Standardeingabe |
| `lines` `words` `ints` | alle Zeilen, Wörter oder Zahlen, werden nach und nach gelesen |
| `input` | die gesamte Standardeingabe |
| `read(pfad)` `write(pfad,s)` | Datei lesen und schreiben |
| `bytes liste` | rohe Bytes ausgeben |
| `time` | Zeit in Sekunden |

Wörter zählen, die häufigsten zuerst:

```mote
write("/tmp/mote-beispiel.txt","ei rot ei blau rot ei")
c=tally read("/tmp/mote-beispiel.txt").split()
for w in sort k in c: (-c[k],k): "{w} {c[w]}"
```
```ausgabe
ei 3
rot 2
blau 1
```

Mit der Standardeingabe heißt die mittlere Zeile einfach `c=tally words`.

## 13. Module

| Modul | Inhalt |
|---|---|
| `use big` | ganze Zahlen beliebiger Größe |
| `use json` | JSON lesen und schreiben |
| `use md5` | MD5-Prüfsumme |
| `use name` | lädt `name.mo` aus dem Ordner des Programms |

```mote
use big
use json
use md5
x=big 1
for i in 1..=30: x=x*big(i)
x
j=json "{{\"name\":\"Mote\",\"ziele\":[1,2,3],\"tiefe\":{{\"a\":2.5}}}}"
j.at("name").s,len j.at("ziele").a,j.at("tiefe").at("a").f
md5 "hallo"
```
```ausgabe
265252859812191058636308480000000
Mote 3 2.5
598d4c200461b81522a3328565c25f7c
```

## 14. Fehler und Laufzeitverhalten

Ein Laufzeitfehler beendet das Programm mit einer Meldung und dem Rückgabewert 101.

```mote
a=[1,2,3]
i=3
a[i]
```
```fehler
error in line 3: index out of range
```

- Geprüft werden Indizes, Division durch null, fehlerhafte Zahlen in Texten und fehlende Dateien.
- Ein Indexfehler kann am Anfang des betroffenen Schleifendurchlaufs gemeldet werden, weil der Compiler Prüfungen vor die Schleife zieht.
- Ganze Zahlen laufen bei Überlauf um, ohne Meldung.
- Ein Zugriff über `nil` lässt das Programm abstürzen. Eine Meldung mit Zeilennummer gibt es dafür nicht.
- Summen von Fließkommazahlen dürfen umgeordnet werden. Die letzten Stellen können sich zwischen Prozessoren unterscheiden.

## 15. Hinweise für schnelle Programme

- Quantoren und Listen aus Generatoren werden vektorisiert, wenn ihr Rumpf nur mit Zahlen rechnet. Sie sind meist schneller als eine gleichwertige Schleife mit `push`.
- Matrizen (`[i<n j<n: ...]`) liegen zusammenhängend im Speicher, Listen von Listen nicht immer.
- Große Mengen veränderlicher Structs sind die schwächste Stelle, weil jedes Element hinter einem Verweis liegt. Mehrere parallele Zahlenlisten sind dann deutlich schneller.
- Felder, die man nie ändert, erlauben dem Compiler, kleine Structs direkt abzulegen.
- `--small` halbiert die Programmgröße ungefähr, kostet aber Tempo.
