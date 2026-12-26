First published version of Mote, a standalone programming language with three goals: few tokens, little hardware, high speed.

## Installation

Requires Linux on x86-64 (on Windows for example through WSL), Python 3.12 or newer as well as clang and lld in version 18.

```
sudo apt install clang lld python3
wget https://github.com/program3939/mote/releases/download/v2.0/mote-2.0.tar.gz
tar xzf mote-2.0.tar.gz && cd mote-2.0
./mote -e 'sum x<10: x*x'
```

## Contents

- compiler with complete type inference, produces standalone programs without libc
- memory management through regions with a two-generation collector
- SIMD generation for number loops
- modules `big`, `json` and `md5`
- guide with verified examples, 30 example programs, tests

## Status compared with Rust

Measured on 35 foreign tasks, with the compiler frozen before each round:

- **Tokens:** 3.1 times fewer on average, fewer in 34 of 35 tasks
- **RAM:** less in 23 of 35 tasks, often more with large amounts of data
- **Speed:** about level on average, clearly faster or slower depending on the task

All single values are in the [report](https://github.com/program3939/mote/blob/v2.0/REPORT.md).

## Known limits

- no threads, no networking, no regular expressions
- access through `nil` crashes, without a message giving the line number
- mature only on Linux with x86-64
- young compiler, not meant for production use

## License

Free for private and other noncommercial purposes. Companies and self-employed people need a [paid license](https://github.com/program3939/mote/blob/v2.0/COMMERCIAL.md).
