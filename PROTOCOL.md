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
