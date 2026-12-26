# Architecture of compiler and runtime

This document describes how a `.mo` file becomes a standalone program and how the runtime manages memory. It is meant for anyone who wants to understand or change the compiler.

## Overview

```
file.mo
   |  parse.py     lexer and parser: indentation, generators, quantifiers
   |  infer.py     type inference over the whole program, specialisation of functions
   |  rect.py      lists of number lists become flat matrices where that is provably safe
   |  gen.py       code generation: LLVM IR, regions, index checks
   |     kernel.py    picks pure number loops and proves their index bounds
   |     lanes.py     generates SIMD code for them
   v
LLVM IR  +  rt.c (as bitcode)
   |  clang and lld 18: optimisation across both parts, static linking without libc
   v
executable
```

| File | Lines | Purpose |
|---|--:|---|
| `mote` | 86 | command line, calls clang and lld |
| `parse.py` | 486 | lexer, parser |
| `infer.py` | 556 | type inference |
| `rect.py` | 87 | matrix detection |
| `gen.py` | 1705 | code generation |
| `kernel.py` | 317 | selection and checking of number kernels |
| `lanes.py` | 1707 | SIMD generation |
| `rt.c` | 644 | runtime |
| `lib/*.mo` | 399 | modules written in Mote itself |

## Type inference

- There are no type annotations. Every expression gets a type cell, cells are unified (references) or promoted (numbers).
- Numbers climb a ladder: bit, natural number of b bits, integer, floating point number.
- The bit width is part of the type. Below 63 bits it means "never negative and less than 2^b". This allows smaller storage and cheap unsigned division.
- Functions are compiled separately for each incompatible combination of argument types. There are no dynamic type checks at run time.

## Values in memory

| Kind | Representation |
|---|---|
| integer, floating point number | 64 bits in registers, only as wide as needed in lists |
| reference to a list, map or struct | 32 bits: address divided by 8 |
| string | 64-bit value: address in the lower 35 bits, length in the upper 29 bits |
| list | header of four 32-bit words, data in a separate buffer |
| map | open addressing, key and value stored inline |
| small immutable struct | as a value, without a reference |

This gives the upper limits: about 32 GB of heap and 512 MB per string. Objects carry neither a type header nor a reference count, because the types are known at compile time.

## Memory management

There is no manual freeing, no reference counting and no collector that stops the program at arbitrary points.

**Areas**

| Area | Addresses | Contents |
|---|---|---|
| T | 4 to 16 GB | new objects, strings and small buffers, allocated sequentially |
| P | 16 to 28 GB | grown buffers in powers of two with free lists |
| K | 28 to 32 GB | strings that were stored in older containers |
| S | 32 to 40 GB | work space of the collector |

The address ranges are only reserved. Memory is used only where the program actually touches it.

**Regions.** A region is a loop iteration or a function call. At its end the compiler knows every variable that can still point to memory from the region.

1. If none points into it, a single store frees everything. This is the normal case.
2. If one still does, the region keeps growing until it exceeds a threshold.
3. Then the collector copies the survivors together. It starts from those variables and from the older containers recorded by a write barrier.

**Two generations.** A minor collection only looks at what was created since the last one. Whatever survives counts as old afterwards. Only when enough of that has accumulated (from 8 MB) does a major collection examine the whole region. Without this separation, growing data structures would be copied completely again and again.

**Further details**

- Loops that rarely allocate open their region only after the first allocation. Otherwise they cost one comparison.
- The threshold follows the survival rate, but wastes at most 36 MB on that estimate.
- From 32 MB on, the runtime asks for huge memory pages. It returns larger leftovers to the operating system.
- A growing string (`s+=t`) gets spare room, so that repeated appending stays linear.

## Index checks

Every access is checked, but rarely in the innermost loop:

- If the range is known at compile time, the check disappears.
- Accesses of the form `a[n+c]` in every iteration become part of the loop bound. If the loop ends too early because of that, the error message follows.
- Number kernels check their bounds once before they start. If the check fails, the ordinary path runs and reports the exact place.

## Number kernels and SIMD

Quantifiers (`sum`, `max`, `count` and others) and lists built from generators whose body only computes with numbers go to `lanes.py` as separate functions. There:

- A range analysis finds the smallest suitable width for every value. The narrower the value, the more of them fit into a register.
- Generation runs several times until the ranges no longer change. The text of the last round is the program.
- Recurrences on tables, such as the edit distance, are computed along the diagonals. If only the last element is read, the table is not stored.
- Matrix products are split into tiles that fit into registers and cache.
- If a kernel does not pay off, the ordinary code is used.

## Other general optimisations

- Small recursive functions are inlined into themselves several times.
- Lists of fixed size that are only indexed live outside the heap, without a header.
- Short loops with a constant count are written out.
- Sorting detects existing order, packs several numeric keys into one word and otherwise uses a stable radix sort.
- `exp`, `log` and `pow` are own implementations with tables from `dev/mathtab.py`.
- `[...].join(...)` writes directly into the result, without an intermediate list.

## Runtime without libc

`rt.c` calls the operating system directly and contains everything it needs: input and output, numbers from text and back (exactly rounded), maps, sorting and mathematics. Only the functions that are used end up in the program. That is why a hello world is 920 bytes.

The runtime is compiled once per configuration and stored as `mote-rt-<checksum>.o` in the temporary folder.

## Target platforms

| Platform | Status |
|---|---|
| Linux on x86-64 | complete, SIMD with SSE2, AVX2 or AVX-512 |
| Linux on RISC-V 64 | runs in an emulator, without SIMD |
| Linux on ARM 64 | example programs run in an emulator, the full test suite has not been run there |

## Inspecting the compiler

```
./mote build file.mo --ir file.ll        look at the generated LLVM IR
./mote build file.mo --small             optimise for size
MOTE_CC=clang-18 ./mote run file.mo      use a different clang
```

For changes to memory management, the test configurations `stress`, `minor` and `gen` matter most. They trigger the collector at almost every possible point, see [BENCHMARKS.md](BENCHMARKS.md#checking-correctness).
