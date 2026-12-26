# Critical audit of the results

The compiler was frozen before the audit and not changed. All scripts and raw data are in `audit/`.

## Summary

| Original claim | After the audit |
|---|---|
| 4× fewer tokens | Holds against idiomatic Rust, but a typical task is closer to **3×**. In addition, a one-time cost of about 750 tokens for the language description. |
| 4.2× faster | Holds only for the own tasks against normally written Rust. On foreign tasks **1.1×**, against the best possible Rust **1.04×**. |
| 129× smaller programs | **Does not hold.** Against Rust without the standard library 0.9× to 1.25×, with larger programs Mote becomes larger. |
| 18× less memory | **Does not hold.** Without the standard library the median is 1.14×. |
| Identical function | Only for valid input. Floating point sums can differ in the last digit. |

## 1. Did Rust have all optimisations?

LTO, `codegen-units=1`, `panic=abort`, `strip` and `target-cpu=native` were active. Profile-guided optimisation and full 512-bit vectors were tested afterwards (`audit/flags.py`). They change little, most of all for `sumdiv` (1.36× becomes 1.09×).

## 2. Are algorithms and behaviour comparable?

**Algorithms: partly not.** Under the hood, Mote replaces methods where the own Rust code used the obvious one: selection instead of sorting (`median`), bits instead of bytes (`sieve`), reading as a stream instead of in one piece (`ints`), a faster hash function (`words`), memoised intermediate results (`fib`).

If Rust may choose algorithm and details freely for each task (`audit/expert.py`), 1.04× remains on average. Mote wins 9 of 15. Rust is then 6.5× faster in the sieve, 2.2× in the edit distance and 1.9× in the primes. This Rust code needs 6.3× as many tokens.

**Behaviour: not the same.** With malformed input Rust aborts, while Mote carries on and yields wrong values without a message:

| Input | Rust | Mote |
|---|---|---|
| `12abc 5` | aborts | 17 |
| `99999999999999999999 1` | aborts | 7766279631452241920 |
| second line missing (`edit`) | aborts | 3 |

Rust also checks indices, Mote does not. Sums of floating point numbers can differ in the last digit (from the 16th digit on in `spectral`).

## 3. Size and memory without the standard library

All 17 Rust programs were built from the same source code with `no_std`, without libc and with the linker options of Mote (`audit/nostd.py`). Debug symbols were always removed.

| Rust variant | Size relative to Mote | RAM relative to Mote |
|---|--:|--:|
| with the standard library (original comparison) | 129× | 17.6× |
| `no_std` | 3.1× | |
| `no_std`, lean number output as in Mote | 1.25× | 1.7× (median 1.14×) |
| the same with `opt-level=z` | **0.89×**, Rust is smaller | |

The remaining RAM difference has two causes: Mote reads input as a stream and stores truth values as bits. Both would be possible in Rust as well.

## 4. Do the advantages hold for large, complex applications?

**There is no evidence for that, and several things speak against it.**

**Foreign tasks** (`audit/holdout.py`): of 18 tasks from the collection [Programming-Language-Benchmarks](https://github.com/hanabi1224/Programming-Language-Benchmarks), only 6 could be written in Mote, 3 of them with exactly the same output. Among other things, strings, data structures, hash tables, big numbers and networking are missing.

| Task | simple Rust / Mote | fastest Rust / Mote |
|---|--:|--:|
| nsieve | 1.29× | 0.80× |
| fannkuch | 0.68× | 0.36× |
| nbody | 0.98× | 0.97× |
| spectral | 1.71× | 1.11× |
| mandelbrot (without checksum) | 1.29× | 1.09× |
| lru (same data structure) | 0.98× | 0.98× |
| **Mean** | **1.11×** | **0.83×** |

**Growth** (`audit/scale.py`):

| Program | Compiling Mote | Compiling Rust | Size Mote | Size Rust |
|---|--:|--:|--:|--:|
| 20 functions | 1.4 s | 3.7 s | 61 KB | 304 KB |
| 60 functions | 3.1 s | 5.1 s | 150 KB | 322 KB |
| 150 functions | 7.0 s | 7.4 s | 339 KB | 377 KB |
| 250 functions | 15.6 s | 8.8 s | **589 KB** | **458 KB** |
| 17 nested levels | over 60 s | 3.5 s | | |

About two thirds of the size growth comes from vectorising every loop: without it, 60 functions take 47 instead of 150 KB, while Rust's own share is 25 KB. Mote also inlines every function at every call site. With deep nesting the effort therefore grows exponentially. This is a design flaw, not a measuring problem.

## 5. How were the averages obtained?

- 17 benchmarks, 15 counted for time. `hello` and `fib` are excluded, with them it would have been 5.9×.
- Geometric mean of the ratios, for each program the fastest of 5 to 25 alternating runs. With the median run it would be 3.85× instead of 4.15×.
- 95 % range for a different choice of tasks: 2.7× to 6.4×.
- On this virtual machine, identical programs vary by 24 % in the median and by 79 % in the worst case.

**The most serious flaw:** all tasks, both versions and the compiler come from the same source, and the compiler was improved on exactly these tasks. The gap between 4.2× (own tasks) and 1.1× (foreign tasks) shows how strong this effect is.

## What remains

1. **Tokens:** about 3× fewer in typical tasks, also compared with foreign Rust code. Worthwhile from about 6 small programs per prompt.
2. **Speed without effort:** in computing kernels that fit the model, short Mote code reaches the speed of elaborately optimised Rust.

Not examined: real weak devices, energy consumption, the error rate of LLMs when writing Mote, repetition by third parties.
