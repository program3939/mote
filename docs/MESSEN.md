# Messungen nachstellen und Korrektheit prüfen

Alle Zahlen in [BERICHT.md](../BERICHT.md) stammen aus den Skripten in diesem Repository. Die Regeln dafür stehen in [PROTOCOL.md](../PROTOCOL.md).

## Voraussetzungen

| Werkzeug | Zweck | gemessen mit |
|---|---|---|
| Linux auf x86-64 | Messumgebung | 4 Kerne, Intel Xeon 2,1 GHz mit AVX-512 |
| Python | Compiler und Skripte | 3.13, nötig ist 3.12 oder neuer |
| clang und lld | Codeerzeugung | 18.1 |
| rustc und cargo | Vergleichsprogramme | 1.97 |
| git | fremde Sammlungen laden | |
| Node.js | Token zählen | |

Unter Ubuntu 24.04: `sudo apt install clang lld python3 git nodejs npm`, dazu Rust über [rustup](https://rustup.rs).

## Die drei Testrunden

```
export MOTE_TMP=$HOME/mote-messung
dev/setup.sh                                  # lädt und baut die fremden Rust-Programme
python3 holdout/run.py  meinlauf 5            # Runde 1, 10 Aufgaben
python3 holdout2/run.py meinlauf 5            # Runde 2, 8 Aufgaben
python3 holdout3/run.py meinlauf 3            # Runde 3, 17 Aufgaben
```

`dev/setup.sh` holt jede Sammlung auf genau dem gemessenen Stand (Commit), baut die Rust-Programme mit `opt-level=3` und `target-cpu=native` und erzeugt die Eingabedaten. Einzelne Runden lassen sich angeben, zum Beispiel `dev/setup.sh 2`. Alle Runden zusammen belegen rund 1,5 GB.

Die Skripte übersetzen die Mote-Programme, messen beide Seiten, vergleichen die Ausgaben und schreiben `holdoutN/meinlauf.json`.

- Der Faktor ist die Zeit von Rust geteilt durch die Zeit von Mote. Über 1 ist Mote schneller.
- `noise` ist das Verhältnis des langsamsten zum schnellsten Lauf, zuerst für Rust, dann für Mote.
- `RSS` ist der höchste Speicherbedarf in KB. 0 heißt, dass der Wert unter der Messgrenze liegt.
- `size` nennt die Programmgrößen in Byte: Rust, Mote und in den Runden 1 und 2 auch Mote mit `--small`.
- Bei `jsonavg` und `loops` meldet das Skript erwartungsgemäß `see output` oder `see`. Beim ersten weichen die letzte Stelle einer Fließkommasumme und die Schreibweise des Exponenten ab, beim zweiten enthält die Aufgabe eine Zufallszahl.

### Den eingefrorenen Compiler messen

Unabhängig sind nur die Zahlen des Compilers, der vor dem Öffnen der Aufgaben eingefroren wurde. Die Stände sind in der Historie erhalten:

| Stand | Commit | Inhalt |
|---|---|---|
| eingefroren | [`9da6fd0`](https://github.com/program3939/mote/commit/9da6fd0039) | Compiler vor dem Öffnen der Testrunde 1 |
| eingefroren2 | [`3e820be`](https://github.com/program3939/mote/commit/3e820be371) | Compiler vor dem Öffnen der Testrunde 2 |
| eingefroren3 | [`b84de32`](https://github.com/program3939/mote/commit/b84de32d90) | Compiler vor dem Öffnen der Testrunde 3 |
| testergebnis | [`2aa3040`](https://github.com/program3939/mote/commit/2aa3040ced) | derselbe Compiler, dazu Testprogramme und Ergebnisse der Runde 1 |
| testergebnis2 | [`27d26be`](https://github.com/program3939/mote/commit/27d26be1b8) | derselbe Compiler, dazu Testprogramme und Ergebnisse der Runde 2 |
| testergebnis3 | [`5ea096a`](https://github.com/program3939/mote/commit/5ea096a4f9) | derselbe Compiler, dazu Testprogramme und Ergebnisse der Runde 3 |
| endstand3 | [`c5b8f73`](https://github.com/program3939/mote/commit/c5b8f73736) | Stand des Berichts nach der dritten Runde |

```
git worktree add ../mote-eingefroren 5ea096a
cd ../mote-eingefroren && python3 holdout3/run.py nochmal 3
```

Die Rohdaten der unabhängigen Läufe liegen in `holdout/frozen.json`, `holdout2/frozen.json` und `holdout3/frozen.json`.

## Token zählen

```
cd dev/tokens && npm install
node round1.mjs && node round2.mjs && node round3.mjs
```

`MOTE_TMP` muss dabei gesetzt sein. Gezählt wird ohne Kommentare und Leerzeilen, in Runde 3 außerdem ohne `use`-Zeilen und nur mit den Teilen der Rust-Dateien, die zur Aufgabe gehören. Die Hauptzahl verwendet den Tokenizer o200k. Zum Vergleich laufen vier weitere mit, die Verhältnisse liegen dicht beieinander.

## Alltagsprogramme

`dev/pairs` enthält 30 Programme, jeweils in Mote und in Rust mit denselben Algorithmen. Beide Fassungen stammen aus diesem Projekt und sind deshalb kein unabhängiger Beleg.

```
dev/setup.sh 2                                # nur für das Messwerkzeug nötig
python3 dev/pairs/run.py
```

## Entwicklungsaufgaben

`dev/run.py`, `dev/check.py` und `dev/all.py` messen und prüfen die Aufgaben, an denen der Compiler entwickelt wurde. Sie brauchen zusätzlich einen Klon von [hanabi1224/Programming-Language-Benchmarks](https://github.com/hanabi1224/Programming-Language-Benchmarks), dessen Pfad in der Variablen `PLB` steht. `dev/all.py` setzt außerdem voraus, dass `v1/bench/bench.py`, `dev/v1tasks.py`, `dev/run.py` und `dev/setup.sh` vorher gelaufen sind.

## Korrektheit prüfen

```
python3 tests/run.py                          # alle 156 Programme in 7 Konfigurationen
python3 tests/run.py native small             # nur einzelne Konfigurationen
python3 tests/docs.py                         # alle Beispiele der Anleitung
python3 tests/once.py                         # jeder Operand wird genau einmal ausgewertet
python3 tests/sorts.py 300                    # Sortieren gegen Python
python3 tests/fuzz.py 30 1                    # zufällige Zahlenprogramme gegen Python
python3 tests/heapfuzz.py 25 1                # zufällige Datenstrukturen gegen Python
tests/floats.sh                               # Zahlenumwandlung gegen die C-Bibliothek
```

Bei den Zufallstests ist die erste Zahl die Anzahl der Programme und die zweite der Startwert.

| Konfiguration | Zweck |
|---|---|
| `native` | wie im normalen Gebrauch, für den eigenen Prozessor |
| `small` | auf Größe optimiert |
| `sse2`, `avx2` | andere Befehlssätze |
| `stress` | Sammlung an jedem Regionsende |
| `minor` | sehr häufige kleine Läufe des Sammlers, gelegentlich große |
| `gen` | Zusammenspiel beider Generationen mit kleinen Schwellwerten |

## Was die Zahlen verfälschen kann

- **Schwankende Maschinen.** Zwischen zwei Neustarts derselben Maschine lagen 10 bis 30 Prozent. Vergleichbar sind nur Faktoren aus demselben Lauf.
- **Andere Prozessoren.** Beide Seiten nutzen `target-cpu=native`. Ohne AVX-512 fällt der Vorsprung bei Zahlenschleifen kleiner aus.
- **Andere Rust-Versionen.** Rust 1.97 enthält einen neueren LLVM als clang 18. Bei CRC32 ist das der entscheidende Unterschied.
- **Sonderfälle.** Die rekursiven Fibonacci-Aufgaben laufen in Mote heute mehrere Hundert Mal schneller, weil LLVM doppelte Aufrufe streicht. Sie ziehen jeden Mittelwert nach oben und sind im Bericht deshalb getrennt ausgewiesen.
