# Mote

Prototype of a programming language for short, fast number-crunching programs. Goals: few LLM tokens, little hardware, high speed. Everything else is secondary, including safety.

This is the first version, kept for reference only. The current language is described in the [main README](../README.md).

```
count n in 2..1e6: all d in 2..=sqrt n: n%d     # counting primes
c=[i j: sum k: a[i,k]*b[k,j]]                   # matrix product
(tally words)[:10]                              # most frequent words from stdin
```

## Usage

Requirements: Linux, Python 3.12+, `clang` and `lld` (tested with version 18).

```
./mote run file.mo               # compile and run
./mote build file.mo -o prog     # standalone program without libc
./mote -e 'sum x<100: x*x'       # one-liner
./mote build x.mo --check        # with index checks
./mote build x.mo --target riscv64-unknown-linux-gnu --cpu rv64gc
```

The complete language description is in `SPEC.md`. It has about 750 tokens and therefore fits into any prompt.

## Where the lead comes from

Like Rust, Mote uses LLVM as its backend, even an older version (18 instead of 22). The difference arises before that, from what the language guarantees:

1. **Tokens were measured, not estimated.** `x<n` costs 2 tokens, `x in 0..n` 6, an APL character up to 3. This led to the sigma notation `sum x<n: ...` made of short English words.
2. **Order is not part of the meaning.** Rust first has to prove that loop iterations are independent. In Mote they are by definition. The compiler therefore computes whole loop bodies, including inner loops, for 8 to 64 values at once.
3. **Finished lanes fetch new work immediately.** In Collatz or Mandelbrot, loops end at different times. Free SIMD lanes are refilled instead of waiting.
4. **Numbers have no width.** The compiler derives the value ranges and picks 1, 8, 16, 32 or 64 bits itself. This also lets it prove when fast division is exact or when edge checks can be dropped.
5. **Recurrences only describe dependencies.** Depending on the hardware, `d=[i,j: ... d[i-1,j] ...]` becomes a SIMD wavefront or a single row of memory instead of the whole table.
6. **Functions are pure.** Overlapping recursion is memoised automatically, and a `sort` of which only the median is read does not sort.
7. **No runtime.** No libc, no allocator, no formatting machinery. Only the parts that are used end up in the program.

## Results

The claims were critically audited afterwards, see `AUDIT.md`. Several earlier numbers were misleading. What holds up:

| | against normally written Rust | against the best possible Rust |
|---|---|---|
| Tokens | typically 3× fewer, 4× on average | 11× fewer on average |
| Time, own tasks | 4.2× faster on average (0.9× to 22×) | 1.04×, so a tie |
| Time, 6 foreign tasks | 1.1× | 0.83×, so slower |
| Program size | 129× smaller, but almost only because of the standard library | 0.9× against `no_std`, so no advantage |
| Memory | 18× less, for the same reason | median 1.14× against `no_std` |

Raw values of the own tasks are in `RESULTS.md`.

## Limits

- **No evidence for large applications.** Of 18 foreign tasks, only 6 could be expressed. From about 150 to 250 functions on, Mote programs become larger than Rust programs, and deeply nested functions compile exponentially slowly.
- **Malformed input** leads to wrong results without a message.
- **SSE2 was measured on the same modern CPU**, RISC-V in QEMU. Energy was not measured directly.
- **Whether LLMs write Mote reliably** was not examined.

## What is missing

Strings as values, structures, general hash tables, files and networking, modules, threads, 32-bit microcontrollers. Indices are not checked without `--check`, errors then lead to wrong values or crashes.

## Verifying

```
python3 tests/run.py             # 62 programs in 6 configurations
python3 tests/fuzz.py 400        # random programs against Python
python3 bench/bench.py           # times, sizes, memory (needs rustc)
cd bench/tokens && npm install && node count.mjs
python3 bench/report.py          # generate RESULTS.md again
```

The audit scripts in `audit/` run the same way, `holdout.py` needs the foreign collection and its path in `PLB`. `bench/riscv.py` needs a `qemu-riscv64` with plugin support and the compiled `bench/insn_count_plugin.c`.

## Structure

`front.py` lexer, parser, inlining of functions · `back.py` value ranges and LLVM IR · `rt.c` input/output, sorting, counting · `mote` command line
