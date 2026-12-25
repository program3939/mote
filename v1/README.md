# Mote

Prototyp einer Programmiersprache für kurze, schnelle Rechenprogramme. Ziele: wenig LLM-Tokens, wenig Hardwarebedarf, hohe Geschwindigkeit. Alles andere ist nachrangig, auch Sicherheit.

```
count n in 2..1e6: all d in 2..=sqrt n: n%d     # Primzahlen zählen
c=[i j: sum k: a[i,k]*b[k,j]]                   # Matrixprodukt
(tally words)[:10]                              # häufigste Wörter aus stdin
```

## Benutzen

Voraussetzungen: Linux, Python 3.12+, `clang` und `lld` (getestet mit Version 18).

```
./mote run datei.mo              # übersetzen und ausführen
./mote build datei.mo -o prog    # eigenständiges Programm ohne libc
./mote -e 'sum x<100: x*x'       # Einzeiler
./mote build x.mo --check        # mit Indexprüfung
./mote build x.mo --target riscv64-unknown-linux-gnu --cpu rv64gc
```

Die vollständige Sprachbeschreibung steht in `SPEC.md`. Sie hat rund 750 Tokens und passt damit in jeden Prompt.

## Woher der Vorsprung kommt

Mote nutzt wie Rust LLVM als Backend, sogar eine ältere Version (18 statt 22). Der Unterschied entsteht davor, durch das, was die Sprache garantiert:

1. **Tokens wurden gemessen, nicht geschätzt.** `x<n` kostet 2 Tokens, `x in 0..n` 6, ein APL-Zeichen bis zu 3. Daraus entstand die Σ-Notation `sum x<n: ...` aus kurzen englischen Wörtern.
2. **Reihenfolge ist nicht Teil der Bedeutung.** Rust muss erst beweisen, dass Schleifendurchläufe unabhängig sind. In Mote sind sie es per Definition. Der Compiler rechnet deshalb ganze Schleifenkörper samt innerer Schleifen für 8 bis 64 Werte gleichzeitig.
3. **Fertige Spuren holen sich sofort neue Arbeit.** Bei Collatz oder Mandelbrot enden Schleifen verschieden früh. Freie SIMD-Spuren werden nachgefüllt, statt zu warten.
4. **Zahlen haben keine Breite.** Der Compiler leitet die Wertebereiche ab und wählt 1, 8, 16, 32 oder 64 Bit selbst. Damit beweist er auch, wann schnelle Division exakt ist oder Randprüfungen entfallen.
5. **Rekurrenzen beschreiben nur Abhängigkeiten.** Aus `d=[i,j: ... d[i-1,j] ...]` wird je nach Hardware eine SIMD-Wellenfront oder eine einzelne Zeile Speicher statt der ganzen Tabelle.
6. **Funktionen sind rein.** Überlappende Rekursion wird automatisch gemerkt, ein `sort`, aus dem nur der Median gelesen wird, sortiert nicht.
7. **Keine Laufzeit.** Kein libc, kein Allokator, keine Formatierungsmaschinerie. Nur benutzte Teile landen im Programm.

## Ergebnisse

Die Aussagen wurden nachträglich kritisch geprüft, siehe `AUDIT.md`. Mehrere frühere Zahlen waren irreführend. Belastbar ist:

| | gegen normal geschriebenes Rust | gegen bestmögliches Rust |
|---|---|---|
| Tokens | typisch 3× weniger, im Mittel 4× | im Mittel 11× weniger |
| Zeit, eigene Aufgaben | 4,2× schneller im Mittel (0,9× bis 22×) | 1,04×, also Gleichstand |
| Zeit, 6 fremde Aufgaben | 1,1× | 0,83×, also langsamer |
| Programmgröße | 129× kleiner, aber fast nur wegen der Standardbibliothek | 0,9× gegen `no_std`, also kein Vorteil |
| Arbeitsspeicher | 18× weniger, aus demselben Grund | Median 1,14× gegen `no_std` |

Rohwerte der eigenen Aufgaben stehen in `RESULTS.md`.

## Grenzen

- **Keine Belege für große Anwendungen.** Von 18 fremden Aufgaben ließen sich nur 6 ausdrücken. Ab etwa 150 bis 250 Funktionen werden Mote-Programme größer als Rust-Programme, tief verschachtelte Funktionen übersetzen exponentiell langsam.
- **Fehlerhafte Eingaben** führen ohne Meldung zu falschen Ergebnissen.
- **SSE2 wurde auf derselben modernen CPU gemessen**, RISC-V in QEMU. Energie wurde nicht direkt gemessen.
- **Ob LLMs Mote zuverlässig schreiben**, wurde nicht untersucht.

## Was fehlt

Zeichenketten als Werte, Strukturen, allgemeine Hashtabellen, Dateien und Netzwerk, Module, Threads, 32-Bit-Mikrocontroller. Indizes werden ohne `--check` nicht geprüft, Fehler führen dann zu falschen Werten oder Abstürzen.

## Nachprüfen

```
python3 tests/run.py             # 62 Programme in 6 Konfigurationen
python3 tests/fuzz.py 400        # Zufallsprogramme gegen Python
python3 bench/bench.py           # Zeiten, Größen, Speicher (braucht rustc)
cd bench/tokens && npm install && node count.mjs
python3 bench/report.py          # RESULTS.md neu erzeugen
```

Die Prüfskripte in `audit/` laufen ebenso, `holdout.py` braucht die fremde Sammlung und deren Pfad in `PLB`. `bench/riscv.py` braucht ein `qemu-riscv64` mit Plugin-Unterstützung und das übersetzte `bench/insn_count_plugin.c`.

## Aufbau

`front.py` Lexer, Parser, Einsetzen von Funktionen · `back.py` Wertebereiche und LLVM-IR · `rt.c` Ein-/Ausgabe, Sortieren, Zählen · `mote` Kommandozeile
