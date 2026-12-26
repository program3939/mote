# Mote 2.1

Mote is a standalone, general-purpose programming language with three goals: few tokens, little hardware, high speed. The compiler produces standalone Linux and Windows programs without libc and without dependencies.

## Requirements

- Linux on x86-64 (for Windows there is a package of its own)
- Python 3.12 or newer
- clang and lld in version 18

On Ubuntu 24.04:

```
sudo apt install clang lld python3
```

## Getting started

```
tar xzf mote-2.1.tar.gz
cd mote-2.1
./mote -e 'sum x<10: x*x'                             run a one-liner
./mote run tests/prog/csv.mo < tests/prog/csv.in      compile and run
./mote build examples/life.mo -o life && ./life       create a standalone program
```

| Option | Effect |
|---|---|
| `-o file` | name of the generated program |
| `--small` | optimise for size instead of speed |
| `--cpu name` | target processor, the default is the current one (`native`) |
| `--target triple` | other platform, for example `riscv64-unknown-linux-gnu` |
| `--ir file` | save the generated LLVM IR |

If a program is meant for other machines, use `--cpu x86-64-v3` or `--cpu x86-64`. Otherwise it uses instructions that may be missing there. If clang has a different name on the system, set the environment variable `MOTE_CC`, for example `MOTE_CC=clang-18`.

## Contents

| Path | Contents |
|---|---|
| `mote` | command line of the compiler |
| `docs/GUIDE.md` | introduction to the language with verified examples |
| `docs/ARCHITECTURE.md` | compiler, memory management, optimisations |
| `SPEC.md` | complete language description on one page |
| `examples/` | 30 everyday programs |
| `self/` | the compiler written in Mote, `./mote build self/mote.mo` |
| `lib/` | modules `big`, `json` and `md5` |
| `tests/` | test programs, `python3 tests/docs.py` checks the installation |

## Limits

- Threads, networking, regular expressions, random numbers and separate compilation of modules are not available.
- Access through `nil` crashes, without a message giving the line number.
- Integers wrap at 64 bits, without a message.
- RISC-V and ARM have only been run in an emulator so far.
- The compiler is young, silent errors are possible. Mote is not meant for production use.

## License

Mote is free for private and other noncommercial purposes, including schools, universities, charitable organisations and government institutions. **Companies and self-employed people need a paid license.** This also applies to programs compiled with Mote, because they contain parts of the runtime.

- License text: [PolyForm Noncommercial License 1.0.0](LICENSE.md)
- Commercial use and requests: [COMMERCIAL.md](COMMERCIAL.md)

The source code is publicly visible, but because of this restriction Mote is not open source software in the usual sense.
