# Repeating the measurements and checking correctness

All numbers in [REPORT.md](../REPORT.md) were measured on Linux and come from the scripts in this repository. The rules are in [PROTOCOL.md](../PROTOCOL.md).

## Requirements

| Tool | Purpose | measured with |
|---|---|---|
| Linux on x86-64 | measuring environment | 4 cores, Intel Xeon 2.1 GHz with AVX-512 |
| Python | compiler and scripts | 3.13, 3.12 or newer is required |
| clang and lld | code generation | 18.1 |
| rustc and cargo | programs to compare with | 1.97 |
| git | fetching the foreign collections | |
| Node.js | counting tokens | |

On Ubuntu 24.04: `sudo apt install clang lld python3 git nodejs npm`, plus Rust through [rustup](https://rustup.rs).

## The three test rounds

```
export MOTE_TMP=$HOME/mote-bench
dev/setup.sh                                  # fetches and builds the foreign Rust programs
python3 holdout/run.py  myrun 5               # round 1, 10 tasks
python3 holdout2/run.py myrun 5               # round 2, 8 tasks
python3 holdout3/run.py myrun 3               # round 3, 17 tasks
```

`dev/setup.sh` fetches every collection at exactly the measured commit, builds the Rust programs with `opt-level=3` and `target-cpu=native` and creates the input data. Single rounds can be selected, for example `dev/setup.sh 2`. All rounds together take about 1.5 GB.

The scripts compile the Mote programs, measure both sides, compare the outputs and write `holdoutN/myrun.json`.

- The factor is the time of Rust divided by the time of Mote. Above 1, Mote is faster.
- `noise` is the ratio of the slowest to the fastest run, first for Rust, then for Mote.
- `RSS` is the peak memory in KB. 0 means that the value is below the measuring limit.
- `size` lists the program sizes in bytes: Rust, Mote and, in rounds 1 and 2, also Mote with `--small`.
- For `jsonavg` and `loops` the script prints `see output` or `see`, which is expected. In the first, the last digit of a floating point sum and the notation of the exponent differ; the second task contains a random number.

### Measuring the frozen compiler

Only the numbers of the compiler that was frozen before the tasks were opened are independent. These states are preserved in the history:

| State | Commit | Contents |
|---|---|---|
| frozen 1 | [`9da6fd0`](https://github.com/program3939/mote/commit/9da6fd0039) | compiler before test round 1 was opened |
| frozen 2 | [`3e820be`](https://github.com/program3939/mote/commit/3e820be371) | compiler before test round 2 was opened |
| frozen 3 | [`b84de32`](https://github.com/program3939/mote/commit/b84de32d90) | compiler before test round 3 was opened |
| result 1 | [`2aa3040`](https://github.com/program3939/mote/commit/2aa3040ced) | the same compiler plus test programs and results of round 1 |
| result 2 | [`27d26be`](https://github.com/program3939/mote/commit/27d26be1b8) | the same compiler plus test programs and results of round 2 |
| result 3 | [`5ea096a`](https://github.com/program3939/mote/commit/5ea096a4f9) | the same compiler plus test programs and results of round 3 |
| final 3 | [`c5b8f73`](https://github.com/program3939/mote/commit/c5b8f73736) | state of the report after the third round |

```
git worktree add ../mote-frozen 5ea096a
cd ../mote-frozen && python3 holdout3/run.py again 3
```

The raw data of the independent runs are in `holdout/frozen.json`, `holdout2/frozen.json` and `holdout3/frozen.json`. Files named `after*.json` and `final.json` were measured later, when the tasks were already known.

## Counting tokens

```
cd dev/tokens && npm install
node round1.mjs && node round2.mjs && node round3.mjs
```

`MOTE_TMP` must be set. Comments and blank lines are not counted. In round 3, `use` lines are left out as well, and only those parts of the Rust files count that belong to the task. The main number uses the o200k tokenizer. Four others run alongside for comparison, and their ratios are close to each other.

## Everyday programs

`dev/pairs` contains 30 programs, each in Mote and in Rust with the same algorithms. Both versions come from this project, so they are not independent evidence.

```
python3 dev/pairs/run.py                      # on Linux and Windows, needs rustc
```

## Windows

The 30 everyday programs on Windows, measured on 2026-12-26 with `dev/pairs/run.py 7`:

- Intel Core i7-4790K (4 cores, 8 threads, AVX2, no AVX-512), Windows 11 Pro 10.0.26200
- Mote 2.1 with clang and lld 18.1.8, rustc 1.100.1 for `x86_64-pc-windows-msvc` with `opt-level=3`, LTO, one code generation unit and `target-cpu=native`
- best of seven runs, including the start of the process (about 10 ms); peak memory is the largest working set. Even an empty program has one of about 3 MB on Windows
- an ordinary desktop with other programs open, Microsoft Defender switched on

Above 1, Mote is better. Geometric mean: **speed 1.54, peak memory 1.17, file size 9.3**. Mote is faster in 28 of 30 programs and needs less memory in 23 of 30. A second series gave a speed of 1.53; `events` varied the most, with 0.89 and 0.73. Both versions of the programs come from this project, so they are not independent evidence. The three test rounds with foreign tasks have not been repeated on Windows.

| Program | Rust ms | Mote ms | Speed | Rust KB | Mote KB | Memory | Rust bytes | Mote bytes |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| anagram | 71.7 | 41.7 | 1.72 | 14148 | 8772 | 1.61 | 134656 | 29696 |
| bank | 635.6 | 120.0 | 5.30 | 8132 | 6576 | 1.24 | 119296 | 21504 |
| bfs | 678.3 | 569.2 | 1.19 | 60960 | 29932 | 2.04 | 114176 | 15360 |
| crc | 116.1 | 109.9 | 1.06 | 20376 | 4284 | 4.76 | 120320 | 11776 |
| dijkstra | 48.3 | 41.6 | 1.16 | 9640 | 6796 | 1.42 | 115200 | 8704 |
| events | 58.1 | 79.3 | 0.73 | 4312 | 3284 | 1.31 | 114176 | 8704 |
| factor | 115.1 | 112.2 | 1.03 | 4280 | 3248 | 1.32 | 112640 | 5120 |
| fft | 89.8 | 44.4 | 2.02 | 10412 | 21876 | 0.48 | 136704 | 17920 |
| floyd | 75.9 | 67.8 | 1.12 | 5164 | 4532 | 1.14 | 113664 | 6656 |
| grid | 52.3 | 51.8 | 1.01 | 6444 | 3824 | 1.69 | 115712 | 18432 |
| html | 222.7 | 79.3 | 2.81 | 22868 | 67004 | 0.34 | 138752 | 16384 |
| knapsack | 77.0 | 56.6 | 1.36 | 5348 | 4824 | 1.11 | 113152 | 7168 |
| lcs | 42.3 | 65.6 | 0.65 | 4276 | 11040 | 0.39 | 113152 | 14336 |
| life | 211.4 | 108.3 | 1.95 | 4468 | 6756 | 0.66 | 115712 | 15360 |
| linked | 197.1 | 45.8 | 4.31 | 10128 | 5340 | 1.90 | 112640 | 12288 |
| lu | 58.9 | 26.9 | 2.19 | 6040 | 5352 | 1.13 | 135168 | 18432 |
| mergesort | 129.2 | 87.5 | 1.48 | 17724 | 18312 | 0.97 | 113664 | 14848 |
| ngram | 87.8 | 35.8 | 2.45 | 8288 | 12088 | 0.69 | 127488 | 29696 |
| particles | 31.5 | 29.4 | 1.07 | 4304 | 3636 | 1.18 | 133120 | 8704 |
| perms | 58.0 | 57.2 | 1.01 | 4276 | 3252 | 1.31 | 112640 | 5632 |
| prefix | 41.6 | 33.8 | 1.23 | 35816 | 34636 | 1.03 | 115712 | 9728 |
| queensrec | 17.1 | 14.9 | 1.15 | 4288 | 3256 | 1.32 | 114176 | 7168 |
| quicksort | 269.9 | 254.1 | 1.06 | 37548 | 15036 | 2.50 | 113152 | 7168 |
| records | 462.2 | 168.3 | 2.75 | 33848 | 60984 | 0.56 | 167424 | 46592 |
| strsort | 172.8 | 62.4 | 2.77 | 18224 | 13772 | 1.32 | 122368 | 20992 |
| textparse | 137.6 | 43.1 | 3.19 | 22292 | 16940 | 1.32 | 170496 | 36352 |
| tokens | 28.7 | 17.3 | 1.65 | 8884 | 5368 | 1.65 | 120320 | 21504 |
| trie | 232.4 | 203.5 | 1.14 | 89984 | 64192 | 1.40 | 117248 | 15872 |
| unionfind | 281.6 | 213.4 | 1.32 | 19416 | 15032 | 1.29 | 114688 | 7168 |
| vm | 190.2 | 182.1 | 1.04 | 4272 | 3256 | 1.31 | 113664 | 5632 |

## Development tasks

`dev/run.py`, `dev/check.py` and `dev/all.py` measure and check the tasks the compiler was developed with. They also need a clone of [hanabi1224/Programming-Language-Benchmarks](https://github.com/hanabi1224/Programming-Language-Benchmarks), with its path in the variable `PLB`. `dev/all.py` also expects that `v1/bench/bench.py`, `dev/v1tasks.py`, `dev/run.py` and `dev/setup.sh` have been run before.

## Checking correctness

```
python3 tests/run.py                          # all 160 programs in 7 configurations
python3 tests/run.py native small             # only some configurations
python3 tests/docs.py                         # all examples of the guide
python3 tests/once.py                         # every operand is evaluated exactly once
python3 tests/sorts.py 300                    # sorting against Python
python3 tests/fuzz.py 30 1                    # random number programs against Python
python3 tests/heapfuzz.py 25 1                # random data structures against Python
tests/floats.sh                               # number conversion against the C library, Linux only
python3 tests/floats.py                       # number conversion against Python
python3 tests/system.py                       # files, pipes, console, arguments, memory
python3 tests/self.py 50                      # the compiler in Mote against the one in Python
```

In the random tests, the first number is the count of programs and the second the seed. If the environment variable `MOTE` holds the path of a compiled compiler, for example `mote.exe`, the tests use it instead of the version in Python.

| Configuration | Purpose |
|---|---|
| `native` | normal use, for the processor at hand |
| `small` | optimised for size |
| `sse2`, `avx2` | other instruction sets |
| `stress` | a collection at every region end |
| `minor` | very frequent minor collections, major ones now and then |
| `gen` | interplay of both generations with small thresholds |

## What can distort the numbers

- **Fluctuating machines.** Two restarts of the same machine differed by 10 to 30 percent. Only factors from the same run are comparable.
- **Other processors.** Both sides use `target-cpu=native`. Without AVX-512 the lead in number loops is smaller.
- **Other Rust versions.** Rust 1.97 contains a newer LLVM than clang 18. For CRC32 this is the decisive difference.
- **Special cases.** The recursive Fibonacci tasks now run several hundred times faster in Mote, because LLVM removes duplicate calls. They pull every average up and are therefore listed separately in the report.
