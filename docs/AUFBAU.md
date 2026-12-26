# Aufbau von Compiler und Laufzeit

Dieses Dokument beschreibt, wie aus einer `.mo`-Datei ein eigenständiges Programm wird und wie die Laufzeit den Speicher verwaltet. Es richtet sich an alle, die den Compiler verstehen oder verändern wollen.

## Überblick

```
datei.mo
   |  parse.py     Lexer und Parser: Einrückung, Generatoren, Quantoren
   |  infer.py     Typinferenz über das ganze Programm, Spezialisierung der Funktionen
   |  rect.py      Listen von Zahlenlisten werden zu flachen Matrizen, wo das beweisbar geht
   |  gen.py       Codeerzeugung: LLVM IR, Regionen, Indexprüfungen
   |     kernel.py    wählt reine Zahlenschleifen aus und beweist ihre Indexgrenzen
   |     lanes.py     erzeugt dafür SIMD-Code
   v
LLVM IR  +  rt.c (als Bitcode)
   |  clang und lld 18: Optimierung über beide Teile hinweg, statisches Binden ohne libc
   v
ausführbare Datei
```

| Datei | Zeilen | Aufgabe |
|---|--:|---|
| `mote` | 86 | Kommandozeile, Aufruf von clang und lld |
| `parse.py` | 486 | Lexer, Parser |
| `infer.py` | 556 | Typinferenz |
| `rect.py` | 87 | Matrixerkennung |
| `gen.py` | 1705 | Codeerzeugung |
| `kernel.py` | 317 | Auswahl und Prüfung der Zahlenkerne |
| `lanes.py` | 1707 | SIMD-Erzeugung |
| `rt.c` | 644 | Laufzeit |
| `lib/*.mo` | 399 | Module in Mote selbst |

## Typinferenz

- Es gibt keine Typangaben. Jeder Ausdruck bekommt eine Typzelle, Zellen werden vereinigt (Verweise) oder angehoben (Zahlen).
- Zahlen steigen auf einer Leiter: Bit, natürliche Zahl mit b Bit, ganze Zahl, Fließkommazahl.
- Die Bitbreite gehört zum Typ. Unter 63 Bit heißt „nie negativ und kleiner als 2^b“. Daraus folgen kleinere Speicherformen und billige Divisionen ohne Vorzeichen.
- Funktionen werden je unverträglicher Kombination von Argumenttypen einzeln übersetzt. Dynamische Typprüfungen gibt es zur Laufzeit nicht.

## Werte im Speicher

| Art | Darstellung |
|---|---|
| ganze Zahl, Fließkommazahl | 64 Bit in Registern, in Listen nur so breit wie nötig |
| Verweis auf Liste, Map, Struct | 32 Bit: Adresse geteilt durch 8 |
| Zeichenkette | 64-Bit-Wert: Adresse in den unteren 35 Bit, Länge in den oberen 29 Bit |
| Liste | Kopf aus vier 32-Bit-Wörtern, Daten in einem eigenen Puffer |
| Map | offene Adressierung, Schlüssel und Wert direkt im Feld |
| kleiner unveränderlicher Struct | als Wert, ohne Verweis |

Daraus ergeben sich die Obergrenzen: rund 32 GB Heap und 512 MB je Zeichenkette. Objekte tragen weder Typkopf noch Referenzzähler, denn die Typen sind beim Übersetzen bekannt.

## Speicherverwaltung

Es gibt keine Freigabe von Hand, keine Referenzzähler und keinen Sammler, der das Programm an beliebigen Stellen anhält.

**Bereiche**

| Bereich | Adressen | Inhalt |
|---|---|---|
| T | 4 bis 16 GB | neue Objekte, Zeichenketten und kleine Puffer, fortlaufend belegt |
| P | 16 bis 28 GB | gewachsene Puffer in Zweierpotenzen mit Freilisten |
| K | 28 bis 32 GB | Zeichenketten, die in ältere Behälter gespeichert wurden |
| S | 32 bis 40 GB | Arbeitsspeicher des Sammlers |

Die Adressbereiche sind nur reserviert. Belegt wird, was das Programm wirklich berührt.

**Regionen.** Eine Region ist ein Schleifendurchlauf oder ein Funktionsaufruf. An ihrem Ende kennt der Compiler jede Variable, die noch auf Speicher aus der Region zeigen kann.

1. Zeigt keine mehr hinein, genügt ein einziger Schreibzugriff, um alles freizugeben. Das ist der Normalfall.
2. Zeigt noch eine hinein, wächst die Region weiter, bis sie einen Schwellwert überschreitet.
3. Dann kopiert der Sammler die Überlebenden zusammen. Ausgangspunkte sind die genannten Variablen und die älteren Behälter, die eine Schreibsperre notiert hat.

**Zwei Generationen.** Ein kleiner Lauf betrachtet nur, was seit dem letzten Lauf entstanden ist. Was überlebt, gilt danach als alt. Erst wenn sich davon genug angesammelt hat (ab 8 MB), untersucht ein großer Lauf die ganze Region. Ohne diese Trennung würden wachsende Datenstrukturen immer wieder vollständig kopiert.

**Weitere Einzelheiten**

- Schleifen, die selten etwas anlegen, öffnen ihre Region erst nach der ersten Anlage. Der Rest kostet einen Vergleich.
- Der Schwellwert richtet sich nach der Überlebensrate, verschwendet aber höchstens 36 MB auf diese Schätzung.
- Ab 32 MB fordert die Laufzeit große Speicherseiten an. Größere Reste gibt sie an das Betriebssystem zurück.
- Eine wachsende Zeichenkette (`s+=t`) erhält Reserve, damit wiederholtes Anhängen linear bleibt.

## Indexprüfungen

Jeder Zugriff wird geprüft, aber selten in der innersten Schleife:

- Ist der Bereich zur Übersetzungszeit bekannt, entfällt die Prüfung.
- Zugriffe der Form `a[n+c]` in jedem Durchlauf werden Teil der Schleifengrenze. Endet die Schleife deshalb zu früh, folgt die Fehlermeldung.
- Zahlenkerne prüfen ihre Grenzen einmal vor dem Start. Schlägt die Prüfung fehl, läuft der gewöhnliche Weg und meldet die genaue Stelle.

## Zahlenkerne und SIMD

Quantoren (`sum`, `max`, `count` und weitere) und Listen aus Generatoren, deren Rumpf nur mit Zahlen rechnet, gehen als eigene Funktionen an `lanes.py`. Dort gilt:

- Eine Bereichsanalyse bestimmt für jeden Wert die kleinste passende Breite. Je schmaler, desto mehr Werte passen in ein Register.
- Die Erzeugung läuft mehrfach, bis sich die Bereiche nicht mehr ändern. Der Text der letzten Runde ist das Programm.
- Rekurrenzen auf Tabellen, etwa die Editierdistanz, werden entlang der Diagonalen gerechnet. Wird nur das letzte Element gelesen, entfällt die Tabelle.
- Matrixprodukte werden in Kacheln zerlegt, die in Register und Cache passen.
- Lohnt sich ein Kern nicht, bleibt es beim gewöhnlichen Code.

## Weitere allgemeine Optimierungen

- Kleine rekursive Funktionen werden mehrfach in sich selbst eingesetzt.
- Listen mit fester Größe, die nur indiziert werden, liegen ohne Kopf außerhalb des Heaps.
- Kurze Schleifen mit konstanter Anzahl werden ausgeschrieben.
- Sortieren erkennt vorhandene Ordnung, packt mehrere Zahlenschlüssel in ein Wort und nutzt sonst ein stabiles Radixverfahren.
- `exp`, `log` und `pow` sind eigene Implementierungen mit Tabellen aus `dev/mathtab.py`.
- `[...].join(...)` schreibt direkt in das Ergebnis, ohne Zwischenliste.

## Laufzeit ohne libc

`rt.c` ruft das Betriebssystem direkt auf und enthält alles Nötige selbst: Ein- und Ausgabe, Zahlen aus Text und zurück (exakt gerundet), Maps, Sortieren und Mathematik. Nur benutzte Funktionen landen im Programm. Deshalb ist ein Hello World 920 Byte groß.

Die Laufzeit wird je Konfiguration einmal übersetzt und als `mote-rt-<Prüfsumme>.o` im temporären Ordner abgelegt.

## Zielplattformen

| Plattform | Stand |
|---|---|
| Linux auf x86-64 | vollständig, SIMD mit SSE2, AVX2 oder AVX-512 |
| Linux auf RISC-V 64 | läuft im Emulator, ohne SIMD |
| Linux auf ARM 64 | Beispielprogramme laufen im Emulator, die volle Testreihe ist dort nicht gelaufen |

## Den Compiler untersuchen

```
./mote build datei.mo --ir datei.ll      erzeugtes LLVM IR ansehen
./mote build datei.mo --small            auf Größe optimieren
MOTE_CC=clang-18 ./mote run datei.mo     anderen clang verwenden
```

Für Änderungen am Speicherteil sind die Testkonfigurationen `stress`, `minor` und `gen` wichtig. Sie lösen den Sammler an fast jeder möglichen Stelle aus, siehe [MESSEN.md](MESSEN.md#korrektheit-prüfen).
