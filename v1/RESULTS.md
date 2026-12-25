# Messergebnisse

Erzeugt von `bench/report.py` aus den JSON-Rohdaten. Verhältnis > 1: Mote ist besser.

**Achtung:** Größe und RAM messen hier vor allem die Rust-Standardbibliothek, und der Compiler wurde an diesen Aufgaben optimiert. Einordnung in `AUDIT.md`.

## Zeit, Größe, Speicher (AVX-512-CPU, beide mit `native`)

| Aufgabe | Rust ms | Mote ms | schneller | Rust KB | Mote KB | Rust RAM KB | Mote RAM KB |
|---|--:|--:|--:|--:|--:|--:|--:|
| hello: Text ausgeben | 0.9 | 0.2 | 5.2× | 296 | 0.4 | 1992 | 28 |
| sumdiv: Summe mit Teilbarkeitsfilter | 181.3 | 131.0 | 1.4× | 298 | 1.1 | 2012 | 28 |
| mandel: Mandelbrot | 837.0 | 125.9 | 6.6× | 297 | 2.8 | 1972 | 28 |
| collatz: längste Collatz-Kette | 429.1 | 81.7 | 5.2× | 297 | 2.6 | 2016 | 28 |
| primes: Primzahlen per Probedivision | 1072.1 | 307.2 | 3.5× | 297 | 3.0 | 2032 | 28 |
| sieve: Sieb bis 10⁸ | 1447.9 | 292.6 | 4.9× | 298 | 1.5 | 99684 | 12252 |
| matmul: Matrixprodukt 1000² | 333.6 | 31.2 | 10.7× | 319 | 3.2 | 25468 | 23484 |
| spectral: Spektralnorm | 137.6 | 46.5 | 3.0× | 320 | 7.7 | 2088 | 96 |
| nbody: 5-Körper-Simulation | 176.1 | 195.0 | 0.9× | 322 | 3.6 | 2016 | 32 |
| edit: Editierdistanz 20000² | 429.0 | 35.4 | 12.1× | 309 | 5.1 | 2184 | 244 |
| queens: 13 Damen (Rekursion) | 26.6 | 26.6 | 1.0× | 297 | 0.8 | 1996 | 32 |
| life: Game of Life 1000², 500 Schritte | 1164.8 | 52.5 | 22.2× | 300 | 2.4 | 4044 | 1976 |
| ints: 5 Mio. Zahlen summieren | 144.8 | 29.7 | 4.9× | 308 | 2.4 | 52808 | 92 |
| median: Median von 5 Mio. Zahlen | 276.7 | 56.1 | 4.9× | 313 | 4.5 | 91880 | 41080 |
| sort: 5 Mio. Zahlen sortieren | 285.1 | 113.7 | 2.5× | 314 | 6.4 | 91900 | 41104 |
| words: Top-10-Wörter aus 8 Mio. | 332.5 | 68.3 | 4.9× | 323 | 5.0 | 50320 | 11276 |
| fib: fib(42) rekursiv | 575.2 | 0.4 | 1473× | 297 | 0.6 | 1984 | 200 |

Geometrisches Mittel ohne `hello` und `fib`: **4.2× schneller**. Dateigröße 129× kleiner (122× gegenüber Rust mit `opt-level=z`). Arbeitsspeicher 18× kleiner.

## Schwächere Hardware

| Aufgabe | x86-64 von 2003 (nur SSE2), Zeit | RISC-V ohne SIMD, Instruktionen |
|---|--:|--:|
| hello | 6.1× | 18.9× |
| sumdiv | 0.9× | 1.0× |
| mandel | 3.4× | 1.1× |
| collatz | 0.9× | 1.0× |
| primes | 1.0× | 1.2× |
| sieve | 4.7× | 1.5× |
| matmul | 2.4× | 1.3× |
| spectral | 1.8× | 1.0× |
| nbody | 1.1× | 1.4× |
| edit | 2.8× | 1.2× |
| queens | 0.8× | 1.3× |
| life | 7.6× | 2.0× |
| ints | 1.6× | 1.6× |
| median | 2.9× | 2.4× |
| sort | 1.5× | 1.9× |
| words | 2.0× | 4.1× |
| fib | 1478× | 1211× |
| **Mittel (ohne hello, fib)** | **1.9×** | **1.5×** |

## Tokens (o200k-Tokenizer)

| Aufgabe | Mote | Rust | Rust ohne Leerraum | Rust/Mote |
|---|--:|--:|--:|--:|
| hello | 5 | 12 | 11 | 2.4× |
| sumdiv | 20 | 56 | 44 | 2.8× |
| mandel | 61 | 188 | 142 | 3.1× |
| collatz | 40 | 105 | 82 | 2.6× |
| primes | 22 | 74 | 64 | 3.4× |
| sieve | 46 | 120 | 93 | 2.6× |
| matmul | 54 | 248 | 189 | 4.6× |
| spectral | 98 | 288 | 232 | 2.9× |
| nbody | 544 | 1015 | 807 | 1.9× |
| edit | 63 | 191 | 156 | 3.0× |
| queens | 75 | 146 | 107 | 1.9× |
| life | 75 | 296 | 225 | 3.9× |
| ints | 2 | 62 | 50 | 31.0× |
| median | 11 | 74 | 59 | 6.7× |
| sort | 18 | 116 | 87 | 6.4× |
| words | 7 | 148 | 127 | 21.1× |
| fib | 21 | 49 | 37 | 2.3× |

| Tokenizer | Rust/Mote (Mittel) | gegen Rust ohne Leerraum | Summe aller Programme |
|---|--:|--:|--:|
| o200k | 4.0× | 3.2× | 2.7× |
| cl100k | 4.0× | 3.2× | 2.7× |
| claude2 | 3.9× | 3.3× | 2.5× |
| llama3 | 4.0× | 3.2× | 2.8× |
| mistral | 4.1× | 3.1× | 2.4× |

## Gegen von Hand optimiertes Rust

AVX-512-Intrinsics, eigener Hasher, bei `edit` ein besserer Algorithmus (Myers, bitparallel).

| Aufgabe | Mote ms | Rust optimiert ms | Mote schneller | Tokens Mote | Tokens Rust optimiert |
|---|--:|--:|--:|--:|--:|
| mandel | 125.9 | 96.7 | 0.77× | 61 | 586 |
| matmul | 31.2 | 57.2 | 1.84× | 54 | 536 |
| edit | 35.4 | 17.1 | 0.48× | 63 | 489 |
| life | 52.5 | 70.1 | 1.34× | 75 | 583 |
| ints | 29.7 | 55.3 | 1.86× | 2 | 193 |
| words | 68.3 | 196.4 | 2.87× | 7 | 455 |

Mittel: 1.30× bei 18× mehr Tokens auf Rust-Seite.

Ausgaben auf allen drei Plattformen identisch: ja.
