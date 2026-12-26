# Measuring protocol for Mote 2

Laid down before development started (timestamp: first commit of this file). This is a translation, the German original is preserved in the history.

## Development tasks (may influence the compiler)
- the 17 tasks from `v1/bench`
- the 18 tasks from hanabi1224/Programming-Language-Benchmarks whose sources had already been read during the audit of v1

## Test tasks (opened only after the compiler is frozen)
- kostya/benchmarks: all tasks with a Rust version
- attractivechaos/plb2: all tasks with a Rust version
- jinyus/related_post_gen: Rust version

These collections were known beforehand by name and in rough outline. Sources and inputs are opened only after freezing.

## Rules
1. Compiler, runtime and language description are frozen by a commit before the tasks are opened. After that, Mote is not changed for the reported main numbers. Necessary bug fixes are listed individually.
2. Every test task counts. Tasks that cannot be expressed are reported as failures.
3. The Rust version is the foreign original code. In addition, where possible, Rust without the standard library for size and memory.
4. Same data structures and algorithms. If Mote deviates, this is stated and the Rust version is adapted.
5. Reported are geometric mean, median, range, all single values and the variation between runs.
6. Tokens: o200k tokenizer, comments removed.

## Addendum: second test round (laid down before opening)
The first test round has been measured (commit `2aa3040`, `holdout/frozen.json`). After that, general weaknesses were fixed while the ten tasks were known; from now on they count as development tasks.

New test tasks, opened only after freezing (commit `3e820be`):
- bddicken/languages
- frol/completely-unscientific-benchmarks
- niklas-heer/speed-comparison
- jabbalaci/SpeedTests
- drujensen/fib

Rules as above. Every task with a Rust version counts. If there are several Rust versions, the ordinary one counts (without hand-written SIMD, without threads, without `unsafe`); faster versions are mentioned in addition. Collections that cannot be reached are named.

## Third test round (laid down before opening, focus on speed)
All previous tasks and the 30 program pairs in `dev/pairs` are development tasks.

New test tasks, opened only after freezing (commit `b84de32`), so far known only by name:
- kostya/LangArena
- lh3/biofast

Selection: if a collection has more than 16 tasks with a Rust version, the 16 with the smallest MD5 values of their task name (lower case) count. Tasks whose core is a foreign C library are named and counted as well. Mote programs are written once after the Rust original, with the same algorithms and data structures; errors in the Mote program may be fixed, the compiler does not change for the main number. Tasks that cannot be expressed or compute wrong results count as failures.
