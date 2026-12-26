# Mote 2.0

Mote ist eine eigenständige, allgemeine Programmiersprache mit drei Zielen: wenig Token, wenig Hardware, hohe Geschwindigkeit. Der Compiler erzeugt eigenständige Linux-Programme ohne libc und ohne Abhängigkeiten.

## Voraussetzungen

- Linux auf x86-64, unter Windows zum Beispiel über WSL
- Python 3.12 oder neuer
- clang und lld in Version 18

Unter Ubuntu 24.04:

```
sudo apt install clang lld python3
```

## Loslegen

```
tar xzf mote-2.0.tar.gz
cd mote-2.0
./mote -e 'sum x<10: x*x'                             Einzeiler ausführen
./mote run tests/prog/csv.mo < tests/prog/csv.in      übersetzen und starten
./mote build beispiele/life.mo -o life && ./life      eigenständiges Programm erzeugen
```

| Option | Wirkung |
|---|---|
| `-o datei` | Name des erzeugten Programms |
| `--small` | auf Größe statt auf Tempo optimieren |
| `--cpu name` | Zielprozessor, Vorgabe ist der eigene (`native`) |
| `--target tripel` | andere Plattform, zum Beispiel `riscv64-unknown-linux-gnu` |
| `--ir datei` | erzeugtes LLVM IR speichern |

Wer ein Programm auf andere Rechner weitergibt, sollte `--cpu x86-64-v3` oder `--cpu x86-64` angeben. Sonst nutzt es Befehle, die dort vielleicht fehlen. Heißt clang auf dem System anders, hilft die Umgebungsvariable `MOTE_CC`, zum Beispiel `MOTE_CC=clang-18`.

## Inhalt

| Pfad | Inhalt |
|---|---|
| `mote` | Kommandozeile des Compilers |
| `docs/ANLEITUNG.md` | Einführung in die Sprache mit geprüften Beispielen |
| `docs/AUFBAU.md` | Compiler, Speicherverwaltung, Optimierungen |
| `SPEC.md` | vollständige Sprachbeschreibung auf einer Seite (Englisch) |
| `beispiele/` | 30 Alltagsprogramme |
| `lib/` | Module `big`, `json` und `md5` |
| `tests/` | Testprogramme, `python3 tests/docs.py` prüft die Installation |

## Grenzen

- Nicht vorhanden sind Threads, Netzwerk, reguläre Ausdrücke, Zufallszahlen und getrennte Übersetzung von Modulen.
- Ein Zugriff über `nil` stürzt ab, ohne Meldung mit Zeilennummer.
- Ganze Zahlen laufen bei 64 Bit um, ohne Meldung.
- Ausgereift ist nur Linux auf x86-64. RISC-V und ARM laufen bisher nur im Emulator.
- Der Compiler ist jung, stille Fehler sind möglich. Für den produktiven Einsatz ist Mote nicht gedacht.

## Lizenz

Mote ist kostenlos für private und andere nichtkommerzielle Zwecke, auch für Schulen, Hochschulen, gemeinnützige Organisationen und Behörden. **Unternehmen und Selbstständige brauchen eine kostenpflichtige Lizenz.** Das gilt auch für Programme, die mit Mote übersetzt wurden, denn sie enthalten Teile der Laufzeit.

- Lizenztext: [PolyForm Noncommercial License 1.0.0](LICENSE.md)
- Kommerzielle Nutzung und Anfragen: [KOMMERZIELL.md](KOMMERZIELL.md)

Der Quelltext ist öffentlich einsehbar, Mote ist wegen dieser Einschränkung aber keine Open-Source-Software im üblichen Sinn.
