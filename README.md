# Mote

Mote ist eine eigenständige, allgemeine Programmiersprache mit genau drei Zielen:

1. **wenig Token** – Programme sollen so kurz wie möglich sein
2. **wenig Hardware** – kleine Programme, wenig RAM, wenig Prozessorzeit
3. **hohe Geschwindigkeit** – gemessen an optimiertem Rust

Alles andere ist nachrangig. Der Compiler erzeugt eigenständige Linux-Programme ohne libc, ohne Laufzeitumgebung und ohne Abhängigkeiten.

```
f(n)=n<=1?n:f(n-1)+f(n-2)
sum i<arg: f i
```

Das ist ein vollständiges Programm: Es summiert die ersten Fibonacci-Zahlen bis zum Argument der Kommandozeile. Es hat 24 Token, die Rust-Fassung der Vergleichssammlung hat 208.

## Inhalt

- [Stand gegenüber Rust](#stand-gegenüber-rust)
- [Schnellstart](#schnellstart)
- [Beispiele](#beispiele)
- [Die Sprache im Überblick](#die-sprache-im-überblick)
- [Wie es funktioniert](#wie-es-funktioniert)
- [Grenzen](#grenzen)
- [Aufbau des Repositorys](#aufbau-des-repositorys)
- [Tests](#tests)
- [Messungen nachstellen](#messungen-nachstellen)
- [Quellen der Vergleichsprogramme](#quellen-der-vergleichsprogramme)
- [Lizenz](#lizenz)

| Dokument | Inhalt |
|---|---|
| [docs/ANLEITUNG.md](docs/ANLEITUNG.md) | Einführung in die Sprache mit geprüften Beispielen |
| [SPEC.md](SPEC.md) | vollständige Sprachbeschreibung auf einer Seite (Englisch) |
| [docs/AUFBAU.md](docs/AUFBAU.md) | Compiler, Speicherverwaltung, Optimierungen |
| [BERICHT.md](BERICHT.md) | alle Messergebnisse mit Einzelwerten und Einschränkungen |
| [PROTOCOL.md](PROTOCOL.md) | Messregeln, jeweils vor den Testrunden festgelegt |
| [docs/MESSEN.md](docs/MESSEN.md) | Messungen und Tests selbst ausführen |

## Stand gegenüber Rust

Gemessen wurde mit 35 fremden Aufgaben in drei Testrunden. Der Compiler war jeweils eingefroren, bevor die Aufgaben geöffnet wurden. Die Rust-Seite ist der unveränderte Originalcode mit `opt-level=3`, LTO und `target-cpu=native`.

| Ziel | Erreicht? | Ergebnis |
|---|---|---|
| Token | ja | 3,1-mal weniger im Mittel, weniger bei 34 von 35 Aufgaben |
| Programmgröße | ja, mit Einschränkung | 50-mal kleiner als normales Rust, aber nur 1,7-mal kleiner als Rust ohne Standardbibliothek (6 Aufgaben, vor dem letzten Umbau) |
| RAM | nicht allgemein | weniger bei 23 von 35 Aufgaben, bei großen Datenmengen oft mehr |
| Geschwindigkeit | nicht allgemein | in der dritten Runde 1,19-mal so schnell im Mittel, schneller bei 9 von 17 Aufgaben |

Zur Geschwindigkeit gehört eine Einschränkung: Zwei der 17 Aufgaben sind schlecht vergleichbar. Ohne sie sind es 0,95, Mote liegt dann also etwa gleichauf mit Rust.

**Klar schneller** ist Mote bei Zahlenschleifen, die sich vektorisieren lassen, beim Sortieren und beim Anlegen vieler kleiner Objekte.

**Langsamer** ist es bei veränderlichen Structs in großen Listen, bei sehr großen Ganzzahlen und bei Interpreterschleifen.

Eine Auswahl aus der dritten Runde, gemessen mit dem eingefrorenen Compiler. Über 1 ist Mote schneller:

| Aufgabe | Tempo | Token Rust / Mote |
|---|--:|--:|
| FASTQ zählen | 3,13 | 380 / 113 |
| Sortieren | 2,78 | 372 / 75 |
| Binärbäume aus Objekten | 2,43 | 376 / 136 |
| JSON schreiben | 1,17 | 536 / 263 |
| Brainfuck, rekursiv | 1,00 | 854 / 400 |
| A*-Suche | 0,91 | 1153 / 445 |
| Neuronales Netz | 0,73 | 1780 / 590 |
| Labyrinth, Breitensuche | 0,48 | 2042 / 645 |
| CRC32 bitweise | 0,26 | 482 / 128 |

Alle Werte, auch die schlechten, stehen in [BERICHT.md](BERICHT.md).

## Schnellstart

Benötigt werden Linux auf x86-64, Python 3.12 oder neuer sowie clang und lld in Version 18. Unter Ubuntu 24.04:

```
sudo apt install clang lld python3
wget https://github.com/program3939/mote/releases/download/v2.0/mote-2.0.tar.gz
tar xzf mote-2.0.tar.gz
cd mote-2.0
```

Das [Download-Paket](https://github.com/program3939/mote/releases/latest) enthält Compiler, Module, Anleitung, Beispiele und Tests. Wer auch die Messungen braucht, klont das Repository:

```
git clone https://github.com/program3939/mote.git
```

Ausprobieren:

```
./mote -e 'sum x<10: x*x'                                Einzeiler ausführen
./mote run tests/prog/csv.mo < tests/prog/csv.in         übersetzen und starten
./mote build tests/prog/sha256.mo -o sha && ./sha        eigenständiges Programm erzeugen
```

| Option | Wirkung |
|---|---|
| `-o datei` | Name des erzeugten Programms |
| `--small` | auf Größe statt auf Tempo optimieren |
| `--cpu name` | Zielprozessor, Vorgabe ist der eigene (`native`) |
| `--target tripel` | andere Plattform, zum Beispiel `riscv64-unknown-linux-gnu` |
| `--ir datei` | erzeugtes LLVM IR speichern |

Wer ein Programm auf andere Rechner weitergibt, sollte `--cpu x86-64-v3` oder `--cpu x86-64` angeben. Sonst nutzt es Befehle, die dort vielleicht fehlen. Heißt clang auf dem System anders, hilft die Umgebungsvariable `MOTE_CC`, zum Beispiel `MOTE_CC=clang-18`.

## Beispiele

**Die zehn häufigsten Wörter der Standardeingabe**

```
c=tally words
for w in (sort k in c: (-c[k],k))[:10]: "{w} {c[w]}"
```

**Matrixprodukt** (48 Token, Rust 291)

```
n=arg
a=[i<n j<n: 1/n/n*(i-j)*(i+j)]
c=[i<n j<n: sum k: a[i,k]*a[k,j]]
c[n//2,n//2]
```

Den Laufbereich von `k` leitet der Compiler aus dem Zugriff ab. Das Produkt zerlegt er selbst in Kacheln für Register und Cache.

**Editierdistanz aller Paare** (96 Token, Rust 682)

```
lev(a,b)=
 d=[i<=len a,j<=len b: i*j?min(d[i-1,j]+1,d[i,j-1]+1,d[i-1,j-1]+(a[i-1]!=b[j-1])):i+j]
 d[-1,-1]
r=[i,a in args,j,b in args,i!=j: lev(a,b)]
"times: {len r}"
"min_distance: {min r}"
```

Die Tabelle `d` greift auf ihre eigenen, bereits berechneten Elemente zu. Der Compiler erkennt das und rechnet entlang der Diagonalen mit SIMD-Befehlen.

**CSV auswerten und gruppieren**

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
```

Weitere Programme: `tests/prog` (Suchbaum, Dijkstra, SHA-256, Huffman, Taschenrechner und mehr), `dev/pairs` (30 Alltagsprogramme, jeweils auch in Rust) und die Ordner `holdout`, `holdout2` und `holdout3`.

## Die Sprache im Überblick

- Blöcke durch Einrückung, keine Deklarationen, keine Typangaben, keine Importe für Grundfunktionen, kein `main`
- vollständige Typinferenz über das ganze Programm, Typfehler werden beim Übersetzen gemeldet
- ein allein stehender Ausdruck gibt sich selbst aus
- Generatoren (`i<n`, `x in a`, `i in 0..n by 2`) in Schleifen, Listen und Quantoren
- Quantoren `sum prod min max count any all argmax argmin sort`
- Tabellen aus Rekurrenzen in einer Zeile
- Listen, Matrizen, Maps, Tupel, Structs, Zeichenketten mit eingebetteten Ausdrücken
- fehlende Schlüssel in Maps lesen sich als null oder leer
- Module `big` (beliebig große Ganzzahlen), `json` und `md5`

Die [Anleitung](docs/ANLEITUNG.md) erklärt alles mit Beispielen.

## Wie es funktioniert

```
datei.mo -> Parser -> Typinferenz -> Matrixerkennung -> Codeerzeugung mit SIMD -> LLVM -> Programm
```

- **Speicher ohne Freigabe von Hand und ohne Referenzzähler.** Jeder Schleifendurchlauf ist eine Region. Entkommt nichts, wird sie mit einem einzigen Speicherzugriff geleert. Sonst kopiert ein Sammler mit zwei Generationen die Überlebenden an der Grenze des Durchlaufs.
- **Kompakte Daten.** Verweise sind 32 Bit breit, Objekte haben keinen Kopf für Typ oder Zähler, Zahlenlisten sind nur so breit wie nötig.
- **Indexprüfungen vor der Schleife.** Jeder Zugriff ist geprüft, aber selten in der innersten Schleife.
- **Eigene SIMD-Erzeugung** für Schleifen, die nur mit Zahlen rechnen. Alles Übrige geht den gewöhnlichen Weg über LLVM.
- **Laufzeit ohne libc.** Nur benutzte Funktionen landen im Programm. Ein Hello World ist 920 Byte groß, mit `--small` 776 Byte.

Einzelheiten stehen in [docs/AUFBAU.md](docs/AUFBAU.md).

## Grenzen

- **Nicht vorhanden:** Threads, Netzwerk, reguläre Ausdrücke, Zufallszahlen und getrennte Übersetzung von Modulen.
- **Sicherheit:** Ein Zugriff über `nil` stürzt ab, ohne Meldung mit Zeilennummer. Rust schließt solche Fehler beim Übersetzen aus.
- **Structs in Listen** liegen hinter Verweisen, wenn sie veränderlich sind. Bei großen Datenmengen kostet das Zeit und RAM. Das ist die wichtigste Baustelle.
- **Ganze Zahlen** laufen bei 64 Bit um, ohne Meldung.
- **Fließkommasummen** dürfen umgeordnet werden, die letzten Stellen können abweichen.
- **Obergrenzen:** rund 32 GB Heap, 512 MB je Zeichenkette.
- **Plattformen:** ausgereift ist nur Linux auf x86-64. RISC-V und ARM laufen im Emulator, ohne eigene SIMD-Tests.
- **Reife:** Der Compiler ist jung. Beim Testen traten mehrere stille Speicherfehler auf. Sie sind behoben, weitere sind möglich. Für den produktiven Einsatz ist Mote nicht gedacht.

## Aufbau des Repositorys

| Pfad | Inhalt |
|---|---|
| `mote` | Kommandozeile des Compilers |
| `parse.py` `infer.py` `rect.py` `gen.py` | Parser, Typinferenz, Matrixerkennung, Codeerzeugung |
| `kernel.py` `lanes.py` | SIMD-Kerne für Zahlenschleifen |
| `rt.c` | Laufzeit: Speicher, Maps, Zeichenketten, Ein- und Ausgabe, Mathematik |
| `lib/` | Module `big`, `json`, `md5`, in Mote geschrieben |
| `docs/` | Anleitung, Aufbau, Messen |
| `tests/` | Testprogramme, Zufallstests und ihre Skripte |
| `dev/` | Entwicklungsaufgaben, Messskripte, Einrichtung der Vergleichsprogramme |
| `holdout/` `holdout2/` `holdout3/` | die drei Testrunden mit Programmen und Rohdaten |
| `LICENSE.md` `KOMMERZIELL.md` `NOTICE.md` `DRITTE.md` | Lizenz, Regelung für Unternehmen, Hinweise zu fremden Vorlagen |
| `v1/` | erste Fassung der Sprache mit ihrer kritischen Prüfung, nur noch zum Nachlesen |

## Tests

```
python3 tests/run.py          # 156 Programme in 7 Konfigurationen
python3 tests/docs.py         # alle Beispiele der Anleitung
```

Drei der sieben Konfigurationen lösen den Sammler absichtlich ständig aus. Dazu kommen Zufallstests gegen Python für Zahlenprogramme, Datenstrukturen und Sortieren sowie ein Vergleich der Zahlenumwandlung mit der C-Bibliothek. Alle Aufrufe stehen in [docs/MESSEN.md](docs/MESSEN.md#korrektheit-prüfen).

## Messungen nachstellen

```
export MOTE_TMP=$HOME/mote-messung
dev/setup.sh
python3 holdout3/run.py meinlauf 3
```

`dev/setup.sh` lädt die fremden Sammlungen auf genau dem gemessenen Stand und baut deren Rust-Programme. Dafür sind zusätzlich Rust und rund 1,5 GB Platz nötig. Die Tags `eingefroren`, `eingefroren2` und `eingefroren3` markieren den Compiler vor jeder Testrunde. Details in [docs/MESSEN.md](docs/MESSEN.md).

## Quellen der Vergleichsprogramme

Fremder Quelltext ist in diesem Repository nicht enthalten, `dev/setup.sh` lädt ihn bei Bedarf. Die Mote-Programme in den `holdout`-Ordnern sind nach den Rust-Fassungen dieser Sammlungen geschrieben:

| Sammlung | Runde | Lizenz |
|---|---|---|
| [kostya/benchmarks](https://github.com/kostya/benchmarks) | 1 | MIT |
| [attractivechaos/plb2](https://github.com/attractivechaos/plb2) | 1 | CC0 |
| [jinyus/related_post_gen](https://github.com/jinyus/related_post_gen) | 1 | MIT |
| [bddicken/languages](https://github.com/bddicken/languages) | 2 | keine Angabe |
| [frol/completely-unscientific-benchmarks](https://github.com/frol/completely-unscientific-benchmarks) | 2 | Apache 2.0 oder MIT |
| [niklas-heer/speed-comparison](https://github.com/niklas-heer/speed-comparison) | 2 | MIT |
| [jabbalaci/SpeedTests](https://github.com/jabbalaci/SpeedTests) | 2 | MIT |
| [drujensen/fib](https://github.com/drujensen/fib) | 2 | keine Angabe |
| [kostya/LangArena](https://github.com/kostya/LangArena) | 3 | MIT |
| [lh3/biofast](https://github.com/lh3/biofast) | 3 | keine Angabe |
| [hanabi1224/Programming-Language-Benchmarks](https://github.com/hanabi1224/Programming-Language-Benchmarks) | Entwicklung | MIT |

Die Urhebervermerke stehen in [DRITTE.md](DRITTE.md).

## Lizenz

Mote ist kostenlos für private und andere nichtkommerzielle Zwecke, auch für Schulen, Hochschulen, gemeinnützige Organisationen und Behörden. **Unternehmen und Selbstständige brauchen eine kostenpflichtige Lizenz.** Das gilt auch für Programme, die mit Mote übersetzt wurden, denn sie enthalten Teile der Laufzeit.

- Lizenztext: [PolyForm Noncommercial License 1.0.0](LICENSE.md)
- Kommerzielle Nutzung und Anfragen: [KOMMERZIELL.md](KOMMERZIELL.md)

Der Quelltext ist öffentlich einsehbar, Mote ist wegen dieser Einschränkung aber keine Open-Source-Software im üblichen Sinn.
