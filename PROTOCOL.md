# Messprotokoll für Mote 2

Festgelegt vor Beginn der Entwicklung (Zeitstempel: erster Commit dieser Datei).

## Entwicklungsaufgaben (dürfen den Compiler beeinflussen)
- die 17 Aufgaben aus `v1/bench`
- die 18 Aufgaben aus hanabi1224/Programming-Language-Benchmarks, deren Quellen in der Prüfung von v1 bereits gelesen wurden

## Testaufgaben (werden erst nach dem Einfrieren des Compilers geöffnet)
- kostya/benchmarks: alle Aufgaben mit Rust-Fassung
- attractivechaos/plb2: alle Aufgaben mit Rust-Fassung
- jinyus/related_post_gen: Rust-Fassung

Diese Sammlungen waren dem Namen nach und in groben Zügen vorher bekannt. Quelltexte und Eingaben werden erst nach dem Einfrieren geöffnet.

## Regeln
1. Compiler, Laufzeit und Sprachbeschreibung werden vor dem Öffnen per Commit eingefroren. Danach keine Änderung an Mote für die gemeldeten Hauptzahlen. Notwendige Fehlerkorrekturen werden einzeln genannt.
2. Jede Testaufgabe zählt. Nicht ausdrückbare Aufgaben werden als Fehlschlag gemeldet.
3. Die Rust-Fassung ist der fremde Originalcode. Zusätzlich, wo möglich, Rust ohne Standardbibliothek für Größe und Speicher.
4. Gleiche Datenstrukturen und Algorithmen. Weicht Mote ab, wird das genannt und die Rust-Fassung angeglichen.
5. Berichtet werden geometrisches Mittel, Median, Spannweite, alle Einzelwerte und die Laufschwankung.
6. Tokens: o200k-Tokenizer, Kommentare entfernt.

## Nachtrag: zweite Testrunde (festgelegt vor dem Öffnen)
Die erste Testrunde ist gemessen (Tag `testergebnis`, `holdout/frozen.json`). Danach wurden allgemeine Schwächen behoben, dabei waren die zehn Aufgaben bekannt; sie zählen ab jetzt als Entwicklungsaufgaben.

Neue Testaufgaben, erst nach dem Einfrieren (Tag `eingefroren2`) geöffnet:
- bddicken/languages
- frol/completely-unscientific-benchmarks
- niklas-heer/speed-comparison
- jabbalaci/SpeedTests
- drujensen/fib

Regeln wie oben. Es zählt jede Aufgabe mit Rust-Fassung. Gibt es mehrere Rust-Fassungen, zählt die gewöhnliche (ohne handgeschriebenes SIMD, ohne Threads, ohne `unsafe`); schnellere Fassungen werden zusätzlich genannt. Sammlungen, die nicht erreichbar sind, werden genannt.

## Dritte Testrunde (festgelegt vor dem Öffnen, Schwerpunkt Geschwindigkeit)
Alle bisherigen Aufgaben und die 30 Programmpaare in `dev/pairs` sind Entwicklungsaufgaben.

Neue Testaufgaben, erst nach dem Einfrieren (Tag `eingefroren3`) geöffnet, bisher nur dem Namen nach bekannt:
- kostya/LangArena
- lh3/biofast

Auswahl: Hat eine Sammlung mehr als 16 Aufgaben mit Rust-Fassung, zählen die 16 mit den kleinsten MD5-Werten ihres Aufgabennamens (Kleinbuchstaben). Aufgaben, deren Kern eine fremde C-Bibliothek ist, werden genannt und ebenfalls gezählt. Mote-Programme werden einmal nach dem Rust-Original geschrieben, mit denselben Algorithmen und Datenstrukturen; Fehler im Mote-Programm dürfen behoben werden, am Compiler ändert sich für die Hauptzahl nichts. Nicht ausdrückbare oder falsch rechnende Aufgaben zählen als Fehlschlag.

## Verweise
Die oben mit ihrem Tag genannten Stände stehen mit ihrer Commit-Nummer in [docs/MESSEN.md](docs/MESSEN.md#den-eingefrorenen-compiler-messen).
