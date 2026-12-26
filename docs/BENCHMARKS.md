# Repeating the measurements and checking correctness

All numbers in [REPORT.md](../REPORT.md) come from the scripts in this repository. The rules are in [PROTOCOL.md](../PROTOCOL.md).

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
dev/setup.sh 2                                # only needed for the measuring tool
python3 dev/pairs/run.py
```

## Development tasks

`dev/run.py`, `dev/check.py` and `dev/all.py` measure and check the tasks the compiler was developed with. They also need a clone of [hanabi1224/Programming-Language-Benchmarks](https://github.com/hanabi1224/Programming-Language-Benchmarks), with its path in the variable `PLB`. `dev/all.py` also expects that `v1/bench/bench.py`, `dev/v1tasks.py`, `dev/run.py` and `dev/setup.sh` have been run before.

## Checking correctness

```
python3 tests/run.py                          # all 156 programs in 7 configurations
python3 tests/run.py native small             # only some configurations
python3 tests/docs.py                         # all examples of the guide
python3 tests/once.py                         # every operand is evaluated exactly once
python3 tests/sorts.py 300                    # sorting against Python
python3 tests/fuzz.py 30 1                    # random number programs against Python
python3 tests/heapfuzz.py 25 1                # random data structures against Python
tests/floats.sh                               # number conversion against the C library
```

In the random tests, the first number is the count of programs and the second the seed.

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
