# Mote

Mote is a standalone, general-purpose programming language with exactly three goals:

1. **few tokens** – programs should be as short as possible
2. **little hardware** – small programs, little RAM, little processor time
3. **high speed** – measured against optimised Rust

Everything else is secondary. The compiler produces standalone programs for Linux and Windows without libc, without a runtime environment and without dependencies. It is written in Mote itself.

```
f(n)=n<=1?n:f(n-1)+f(n-2)
sum i<arg: f i
```

This is a complete program: it adds up the first Fibonacci numbers up to the argument on the command line. It has 24 tokens, the Rust version of the benchmark collection has 208.

## Contents

- [Status compared with Rust](#status-compared-with-rust)
- [Quick start](#quick-start)
- [Examples](#examples)
- [The language at a glance](#the-language-at-a-glance)
- [How it works](#how-it-works)
- [Limits](#limits)
- [Layout of the repository](#layout-of-the-repository)
- [Tests](#tests)
- [Repeating the measurements](#repeating-the-measurements)
- [Sources of the benchmark programs](#sources-of-the-benchmark-programs)
- [License](#license)

| Document | Contents |
|---|---|
| [docs/GUIDE.md](docs/GUIDE.md) | introduction to the language with verified examples |
| [SPEC.md](SPEC.md) | complete language description on one page |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | compiler, memory management, optimisations |
| [REPORT.md](REPORT.md) | all results with single values and restrictions |
| [PROTOCOL.md](PROTOCOL.md) | measuring rules, laid down before each test round |
| [docs/BENCHMARKS.md](docs/BENCHMARKS.md) | running the measurements and tests yourself |

## Status compared with Rust

These numbers were measured on Linux. Measurements on Windows are in [docs/BENCHMARKS.md](docs/BENCHMARKS.md#windows).

The measurements use 35 foreign tasks in three test rounds. The compiler was frozen each time before the tasks were opened. The Rust side is the unchanged original code with `opt-level=3`, LTO and `target-cpu=native`.

| Goal | Reached? | Result |
|---|---|---|
| Tokens | yes | 3.1 times fewer on average, fewer in 34 of 35 tasks |
| Program size | yes, with a restriction | 50 times smaller than normal Rust, but only 1.7 times smaller than Rust without the standard library (6 tasks, before the last rebuild) |
| RAM | not in general | less in 23 of 35 tasks, often more with large amounts of data |
| Speed | not in general | 1.19 times as fast on average in the third round, faster in 9 of 17 tasks |

The speed result comes with a restriction: two of the 17 tasks are poorly comparable. Without them the factor is 0.95, so Mote is then about level with Rust.

Mote is **clearly faster** in number loops that can be vectorised, in sorting and in creating many small objects.

It is **slower** with mutable structs in large lists, with very large integers and in interpreter loops.

A selection from the third round, measured with the frozen compiler. Above 1, Mote is faster:

| Task | Speed | Tokens Rust / Mote |
|---|--:|--:|
| Counting FASTQ | 3.13 | 380 / 113 |
| Sorting | 2.78 | 372 / 75 |
| Binary trees from objects | 2.43 | 376 / 136 |
| Writing JSON | 1.17 | 536 / 263 |
| Brainfuck, recursive | 1.00 | 854 / 400 |
| A* search | 0.91 | 1153 / 445 |
| Neural network | 0.73 | 1780 / 590 |
| Maze, breadth-first search | 0.48 | 2042 / 645 |
| CRC32 bit by bit | 0.26 | 482 / 128 |

All values, including the bad ones, are in [REPORT.md](REPORT.md).

## Quick start

### Windows

Mote needs 64-bit Windows 10 or 11 and LLVM 18, nothing else. No Python, no Visual Studio and no Windows SDK.

1. Install [LLVM 18.1.8](https://github.com/llvm/llvm-project/releases/tag/llvmorg-18.1.8) (`LLVM-18.1.8-win64.exe`). It does not have to be in `PATH`.
2. Unpack [mote-2.1-windows.zip](https://github.com/program3939/mote/releases/download/v2.1/mote-2.1-windows.zip) and open a terminal in the folder `mote-2.1`.

```
.\mote -e "sum x<10: x*x"
.\mote run examples\life.mo
.\mote build examples\life.mo -o life.exe
```

`cmd.exe` and PowerShell need double quotes around a one-liner. If the program contains double quotes itself, a file is easier.

### Linux

Mote needs Linux on x86-64, Python 3.12 or newer as well as clang and lld in version 18. On Ubuntu 24.04:

```
sudo apt install clang lld python3
wget https://github.com/program3939/mote/releases/download/v2.0/mote-2.0.tar.gz
tar xzf mote-2.0.tar.gz
cd mote-2.0
```

This [download package](https://github.com/program3939/mote/releases/tag/v2.0) contains version 2.0 of the compiler with modules, guide, examples and tests. The changes of version 2.1 have been compiled for Linux, but not run there yet. To get them, and the measurements as well, clone the repository:

```
git clone https://github.com/program3939/mote.git
```

Trying it out:

```
./mote -e 'sum x<10: x*x'                                run a one-liner
./mote run tests/prog/csv.mo < tests/prog/csv.in         compile and run
./mote build tests/prog/sha256.mo -o sha && ./sha        create a standalone program
```

| Option | Effect |
|---|---|
| `-o file` | name of the generated program |
| `--small` | optimise for size instead of speed |
| `--cpu name` | target processor, the default is the current one (`native`) |
| `--target triple` | other platform, for example `riscv64-unknown-linux-gnu` |
| `--ir file` | save the generated LLVM IR |

If a program is meant for other machines, use `--cpu x86-64-v3` or `--cpu x86-64`. Otherwise it uses instructions that may be missing there. If clang has a different name on the system, set the environment variable `MOTE_CC`, for example `MOTE_CC=clang-18`. On Windows it takes the path of `clang.exe`.

## Examples

**The ten most frequent words of standard input**

```
c=tally words
for w in (sort k in c: (-c[k],k))[:10]: "{w} {c[w]}"
```

**Matrix product** (48 tokens, Rust 291)

```
n=arg
a=[i<n j<n: 1/n/n*(i-j)*(i+j)]
c=[i<n j<n: sum k: a[i,k]*a[k,j]]
c[n//2,n//2]
```

The compiler derives the range of `k` from the access. It splits the product into tiles for registers and cache on its own.

**Edit distance of all pairs** (96 tokens, Rust 682)

```
lev(a,b)=
 d=[i<=len a,j<=len b: i*j?min(d[i-1,j]+1,d[i,j-1]+1,d[i-1,j-1]+(a[i-1]!=b[j-1])):i+j]
 d[-1,-1]
r=[i,a in args,j,b in args,i!=j: lev(a,b)]
"times: {len r}"
"min_distance: {min r}"
```

The table `d` reads its own elements that have already been computed. The compiler recognises this and computes along the diagonals with SIMD instructions.

**Evaluating and grouping CSV**

```
struct R name dept pay
rows=[]
for i,l in lines:
 if i==0 or not len l: continue
 f=l.split(",")
 rows.push(R(f[0].trim(),f[1].trim(),float f[2]))
by={}
for r in rows: by[r.dept].push(r)
for d in sort keys by:
 q=by[d]
 m=sum(r in q: r.pay)/len q
 top=sort r in q: -r.pay
 "{d:10}|{len q:3}|{m:10.2}|{top[0].name}"
```

More programs: `tests/prog` (search tree, Dijkstra, SHA-256, Huffman, calculator and more), `dev/pairs` (30 everyday programs, each also in Rust) and the folders `holdout`, `holdout2` and `holdout3`.

## The language at a glance

- blocks by indentation, no declarations, no type annotations, no imports for basic functions, no `main`
- complete type inference over the whole program, type errors are reported at compile time
- an expression standing alone prints itself
- generators (`i<n`, `x in a`, `i in 0..n by 2`) in loops, lists and quantifiers
- quantifiers `sum prod min max count any all argmax argmin sort`
- tables from recurrences on one line
- lists, matrices, maps, tuples, structs, strings with embedded expressions
- missing keys in maps read as zero or empty
- modules `big` (integers of any size), `json` and `md5`

The [guide](docs/GUIDE.md) explains everything with examples.

## How it works

```
file.mo -> parser -> type inference -> matrix detection -> code generation with SIMD -> LLVM -> program
```

- **Memory without manual freeing and without reference counts.** Every loop iteration is a region. If nothing escapes, it is emptied with a single memory access. Otherwise a collector with two generations copies the survivors at the end of the iteration.
- **Compact data.** References are 32 bits wide, objects have no header for type or count, lists of numbers are only as wide as needed.
- **Index checks in front of the loop.** Every access is checked, but rarely in the innermost loop.
- **Own SIMD generation** for loops that only compute with numbers. Everything else takes the ordinary route through LLVM.
- **Runtime without libc.** Only the functions that are used end up in the program. A hello world is 920 bytes on Linux, 776 bytes with `--small`.

Details are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Limits

- **Not available:** threads, networking, regular expressions, random numbers and separate compilation of modules.
- **Safety:** access through `nil` crashes, without a message giving the line number. Rust rules out such errors at compile time.
- **Structs in lists** live behind references if they are mutable. With large amounts of data this costs time and RAM. It is the most important area for improvement.
- **Integers** wrap at 64 bits, without a message.
- **Floating point sums** may be reordered, the last digits can differ.
- **Upper limits:** about 32 GB of heap, 512 MB per string.
- **Platforms:** Linux on x86-64 is the most mature, 64-bit Windows passes the same tests. RISC-V and ARM run in an emulator, without SIMD tests of their own.
- **Windows:** programs need the addresses from 4 to 40 GB. If address randomisation with high entropy is forced for a single program (Exploit protection), some starts fail with a message. With "Do not allow stripped images" the program does not start at all. Paths are limited to 260 characters. The small unsigned programs may be reported by virus scanners.
- **Maturity:** the compiler is young. Testing revealed several silent memory errors. They are fixed, more are possible. Mote is not meant for production use.

## Layout of the repository

| Path | Contents |
|---|---|
| `self/` | the compiler, written in Mote |
| `mote` `mote.cmd` | command line of the compiler in Python, the reference for `self/` |
| `parse.py` `infer.py` `rect.py` `gen.py` | parser, type inference, matrix detection, code generation |
| `kernel.py` `lanes.py` | SIMD kernels for number loops |
| `rt.c` | runtime for Linux and Windows: memory, maps, strings, input and output, mathematics |
| `lib/` | modules `big`, `json`, `md5`, written in Mote |
| `docs/` | guide, architecture, benchmarks |
| `tests/` | test programs, random tests and their scripts |
| `dev/` | development tasks, measuring scripts, setup of the programs to compare with |
| `holdout/` `holdout2/` `holdout3/` | the three test rounds with programs and raw data |
| `LICENSE.md` `COMMERCIAL.md` `NOTICE.md` `THIRD_PARTY.md` | license, rules for companies, notes on third-party originals |
| `v1/` | first version of the language with its critical audit, kept for reference only |

## Tests

```
python3 tests/run.py          # 160 programs in 7 configurations
python3 tests/docs.py         # all examples of the guide
python3 tests/self.py         # the compiler in Mote against the one in Python
```

Three of the seven configurations deliberately trigger the collector all the time. In addition there are random tests against Python for number programs, data structures and sorting, and a comparison of the number conversion with the C library. All commands are listed in [docs/BENCHMARKS.md](docs/BENCHMARKS.md#checking-correctness).

## Repeating the measurements

```
export MOTE_TMP=$HOME/mote-bench
dev/setup.sh
python3 holdout3/run.py myrun 3
```

`dev/setup.sh` fetches the foreign collections at exactly the measured commits and builds their Rust programs. This also requires Rust and about 1.5 GB of space. The commits with the frozen compiler before each test round are listed in [docs/BENCHMARKS.md](docs/BENCHMARKS.md#measuring-the-frozen-compiler).

## Sources of the benchmark programs

This repository contains no foreign source code, `dev/setup.sh` fetches it on demand. The Mote programs in the `holdout` folders are written after the Rust versions of these collections:

| Collection | Round | License |
|---|---|---|
| [kostya/benchmarks](https://github.com/kostya/benchmarks) | 1 | MIT |
| [attractivechaos/plb2](https://github.com/attractivechaos/plb2) | 1 | CC0 |
| [jinyus/related_post_gen](https://github.com/jinyus/related_post_gen) | 1 | MIT |
| [bddicken/languages](https://github.com/bddicken/languages) | 2 | not stated |
| [frol/completely-unscientific-benchmarks](https://github.com/frol/completely-unscientific-benchmarks) | 2 | Apache 2.0 or MIT |
| [niklas-heer/speed-comparison](https://github.com/niklas-heer/speed-comparison) | 2 | MIT |
| [jabbalaci/SpeedTests](https://github.com/jabbalaci/SpeedTests) | 2 | MIT |
| [drujensen/fib](https://github.com/drujensen/fib) | 2 | not stated |
| [kostya/LangArena](https://github.com/kostya/LangArena) | 3 | MIT |
| [lh3/biofast](https://github.com/lh3/biofast) | 3 | not stated |
| [hanabi1224/Programming-Language-Benchmarks](https://github.com/hanabi1224/Programming-Language-Benchmarks) | development | MIT |

The copyright notices are in [THIRD_PARTY.md](THIRD_PARTY.md).

## License

Mote is free for private and other noncommercial purposes, including schools, universities, charitable organisations and government institutions. **Companies and self-employed people need a paid license.** This also applies to programs compiled with Mote, because they contain parts of the runtime.

- License text: [PolyForm Noncommercial License 1.0.0](LICENSE.md)
- Commercial use and requests: [COMMERCIAL.md](COMMERCIAL.md)

The source code is publicly visible, but because of this restriction Mote is not open source software in the usual sense.
