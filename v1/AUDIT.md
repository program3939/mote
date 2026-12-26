# Kritische Prüfung der Ergebnisse

Der Compiler wurde vor der Prüfung eingefroren und nicht verändert. Alle Skripte und Rohdaten liegen in `audit/`.

## Kurzfassung

| Ursprüngliche Aussage | Nach der Prüfung |
|---|---|
| 4× weniger Tokens | Hält gegen idiomatisches Rust, typische Aufgabe aber eher **3×**. Dazu einmalig rund 750 Tokens Sprachbeschreibung. |
| 4,2× schneller | Hält nur für die eigenen Aufgaben gegen normal geschriebenes Rust. Auf fremden Aufgaben **1,1×**, gegen bestmögliches Rust **1,04×**. |
| 129× kleinere Programme | **Nicht haltbar.** Gegen Rust ohne Standardbibliothek 0,9× bis 1,25×, bei größeren Programmen wird Mote größer. |
| 18× weniger Arbeitsspeicher | **Nicht haltbar.** Ohne Standardbibliothek im Median 1,14×. |
| Identische Funktion | Nur bei gültigen Eingaben. Gleitkommasummen können in der letzten Stelle abweichen. |

## 1. Hatte Rust alle Optimierungen?

LTO, `codegen-units=1`, `panic=abort`, `strip` und `target-cpu=native` waren aktiv. Nachgetestet wurden profilgesteuerte Optimierung und volle 512-Bit-Vektoren (`audit/flags.py`). Das ändert wenig, am meisten bei `sumdiv` (1,36× wird 1,09×).

## 2. Sind Algorithmen und Verhalten vergleichbar?

**Algorithmen: teilweise nicht.** Mote ersetzt unter der Haube Verfahren, bei denen der eigene Rust-Code das naheliegende nutzte: Auswahl statt Sortieren (`median`), Bits statt Bytes (`sieve`), Lesen im Strom statt am Stück (`ints`), schnellere Hashfunktion (`words`), gemerkte Zwischenergebnisse (`fib`).

Darf Rust pro Aufgabe Algorithmus und Details frei wählen (`audit/expert.py`), bleibt im Mittel 1,04×. Mote gewinnt 9 von 15. Rust ist dann beim Sieb 6,5×, bei der Editierdistanz 2,2× und bei den Primzahlen 1,9× schneller. Dieser Rust-Code braucht 6,3× so viele Tokens.

**Verhalten: nicht gleich.** Bei fehlerhaften Eingaben bricht Rust ab, Mote rechnet weiter und liefert falsche Werte ohne Meldung:

| Eingabe | Rust | Mote |
|---|---|---|
| `12abc 5` | Abbruch | 17 |
| `99999999999999999999 1` | Abbruch | 7766279631452241920 |
| zweite Zeile fehlt (`edit`) | Abbruch | 3 |

Rust prüft außerdem Indizes, Mote nicht. Summen von Gleitkommazahlen können in der letzten Stelle abweichen (bei `spectral` ab der 16. Stelle).

## 3. Größe und Speicher ohne Standardbibliothek

Alle 17 Rust-Programme wurden aus demselben Quelltext mit `no_std`, ohne libc und mit Motes Linker-Optionen gebaut (`audit/nostd.py`). Debug-Symbole waren immer entfernt.

| Rust-Variante | Größe im Verhältnis zu Mote | RAM im Verhältnis zu Mote |
|---|--:|--:|
| mit Standardbibliothek (ursprünglicher Vergleich) | 129× | 17,6× |
| `no_std` | 3,1× | |
| `no_std`, schlanke Zahlenausgabe wie in Mote | 1,25× | 1,7× (Median 1,14×) |
| dasselbe mit `opt-level=z` | **0,89×**, Rust ist kleiner | |

Der verbleibende RAM-Unterschied kommt aus zwei Punkten: Mote liest Eingaben im Strom und speichert Wahrheitswerte als Bits. Beides ginge in Rust auch.

## 4. Halten die Vorteile bei großen, komplexen Anwendungen?

**Dafür gibt es keinen Beleg, und einiges spricht dagegen.**

**Fremde Aufgaben** (`audit/holdout.py`): Von 18 Aufgaben der Sammlung [Programming-Language-Benchmarks](https://github.com/hanabi1224/Programming-Language-Benchmarks) ließen sich nur 6 in Mote schreiben, davon 3 mit exakt gleicher Ausgabe. Es fehlen unter anderem Zeichenketten, Datenstrukturen, Hashtabellen, große Zahlen und Netzwerk.

| Aufgabe | einfaches Rust / Mote | schnellstes Rust / Mote |
|---|--:|--:|
| nsieve | 1,29× | 0,80× |
| fannkuch | 0,68× | 0,36× |
| nbody | 0,98× | 0,97× |
| spectral | 1,71× | 1,11× |
| mandelbrot (ohne Prüfsumme) | 1,29× | 1,09× |
| lru (gleiche Datenstruktur) | 0,98× | 0,98× |
| **Mittel** | **1,11×** | **0,83×** |

**Wachstum** (`audit/scale.py`):

| Programm | Übersetzen Mote | Übersetzen Rust | Größe Mote | Größe Rust |
|---|--:|--:|--:|--:|
| 20 Funktionen | 1,4 s | 3,7 s | 61 KB | 304 KB |
| 60 Funktionen | 3,1 s | 5,1 s | 150 KB | 322 KB |
| 150 Funktionen | 7,0 s | 7,4 s | 339 KB | 377 KB |
| 250 Funktionen | 15,6 s | 8,8 s | **589 KB** | **458 KB** |
| 17 verschachtelte Ebenen | über 60 s | 3,5 s | | |

Das Größenwachstum kommt zu rund zwei Dritteln aus der Vektorisierung jeder Schleife: Ohne sie sind es bei 60 Funktionen 47 statt 150 KB, Rusts eigener Anteil liegt bei 25 KB. Außerdem setzt Mote jede Funktion an jeder Aufrufstelle ein. Bei tiefer Verschachtelung wächst der Aufwand deshalb exponentiell. Das ist ein Entwurfsfehler, kein Messproblem.

## 5. Wie entstanden die Mittelwerte?

- 17 Benchmarks, für Zeit 15 gewertet. `hello` und `fib` sind ausgenommen, mit ihnen wären es 5,9× gewesen.
- Geometrisches Mittel der Verhältnisse, je Programm der schnellste von 5 bis 25 abwechselnden Läufen. Mit dem mittleren Lauf wären es 3,85× statt 4,15×.
- 95-%-Bereich bei anderer Aufgabenauswahl: 2,7× bis 6,4×.
- Gleiche Programme schwanken auf dieser virtuellen Maschine im Median um 24 %, im schlimmsten Fall um 79 %.

**Der schwerste Mangel:** Alle Aufgaben, beide Fassungen und der Compiler stammen von derselben Quelle, und der Compiler wurde an genau diesen Aufgaben verbessert. Der Abstand zwischen 4,2× (eigene) und 1,1× (fremde Aufgaben) zeigt, wie stark das wirkt.

## Was übrig bleibt

1. **Tokens:** rund 3× weniger bei typischen Aufgaben, auch gegenüber fremdem Rust-Code. Lohnt sich ab etwa 6 kleinen Programmen je Prompt.
2. **Tempo ohne Aufwand:** Bei Rechenkernen, die zum Modell passen, erreicht kurzer Mote-Code das Tempo von aufwendig optimiertem Rust.

Nicht geprüft: echte schwache Geräte, Energieverbrauch, Fehlerquote von LLMs beim Schreiben von Mote, Wiederholung durch Dritte.
