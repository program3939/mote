# Mote 2

Eigenständige, allgemeine Programmiersprache mit genau drei Zielen: wenig Token, wenig Hardware, hohe Geschwindigkeit. Alles andere ist nachrangig.

    ./mote run datei.mo [argumente]        übersetzen und ausführen
    ./mote build datei.mo -o prog          eigenständiges Programm ohne libc (--small: auf Größe, --cpu, --target)
    ./mote -e 'sum x<10: x*x'              Einzeiler

Benötigt Python 3.12+ und clang/lld 18.

| Datei | Inhalt |
|---|---|
| `SPEC.md` | vollständige Sprachbeschreibung, kurz genug für einen Prompt |
| `PROTOCOL.md` | Messregeln, festgelegt vor Beginn der Entwicklung |
| `parse.py infer.py rect.py gen.py` | Frontend, Typinferenz, Matrixerkennung, Codeerzeugung (LLVM IR) |
| `kernel.py lanes.py` | SIMD-Kernel für reine Zahlenschleifen |
| `rt.c` | Laufzeit: Regionen, kopierender Sammler, Maps, Strings, Ein- und Ausgabe |
| `lib/` | Module in Mote: `big`, `json`, `md5` |
| `tests/` | `run.py` (Programme in 5 Konfigurationen), `fuzz.py` (Zufallsprogramme gegen Python), `floats.sh` |
| `dev/` | Entwicklungsaufgaben und ihre Messungen |
| `v1/` | erste Fassung mit ihrem Audit |

**Speicher ohne Freigabe von Hand und ohne Referenzzähler.** Jede Schleifeniteration ist eine Region. Entkommt nichts, wird sie mit einem einzigen Speicherzugriff geleert; sonst kopiert ein Sammler an der Iterationsgrenze die Überlebenden, sobald die Region auf ein Vielfaches davon gewachsen ist. Verweise sind 32 Bit breit (Heap bis 32 GB, einzelne Strings bis 512 MB).

**Grenzen.** Keine Threads, keine Netzwerkfunktionen, keine regulären Ausdrücke, keine Generics-Deklarationen (nicht nötig, da Inferenz) und keine getrennte Übersetzung. Keine Speichersicherheit beim Zugriff über `nil` (Absturz). Vektorisierung ist auf x86-64 ausgereift, auf RISC-V nur skalar.
