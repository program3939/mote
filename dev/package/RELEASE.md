Mote now runs natively on 64-bit Windows, and the compiler is written in Mote itself.

## Installation on Windows

Requires 64-bit Windows 10 or 11 and [LLVM 18.1.8](https://github.com/llvm/llvm-project/releases/tag/llvmorg-18.1.8) (`LLVM-18.1.8-win64.exe`). Python, Visual Studio, a Windows SDK or WSL are not needed.

Download `mote-2.1-windows.zip` below, unpack it and open a terminal in the folder `mote-2.1`:

```
.\mote -e "sum x<10: x*x"
.\mote run check.mo
```

## Linux

The download package for Linux is still the one of [version 2.0](https://github.com/program3939/mote/releases/tag/v2.0). The source code of 2.1 contains the fixes below for Linux as well. It was cross-compiled on Windows: 1647 of 1674 programs are identical byte by byte to those of 2.0, the others contain the fix for `put`. None of them has been run on Linux yet.

## New

- Windows programs are ordinary `.exe` files that import nothing but `kernel32.dll`
- `mote.exe` is a single program that compiles itself, the version in Python remains as the reference
- functions for driving other programs: `run env has drop warn exepath`
- programs with many global variables compile much faster

## Fixed

- a loop of the form `while ch:` whose variable only changes in the body could run forever
- `put f(x)` evaluated its argument twice
- `i64[n]` after `read` or `write` could contain parts of the file name instead of zeros
- tables whose condition compares two of their own cells stopped the compiler with an internal error

## Known limits

- no threads, no networking, no regular expressions
- access through `nil` crashes, without a message giving the line number
- on Windows, some starts of a program fail with a message if address randomisation with high entropy is forced for it
- virus scanners may report small unsigned programs
- young compiler, not meant for production use

## License

Free for private and other noncommercial purposes. Companies and self-employed people need a [paid license](https://github.com/program3939/mote/blob/v2.1/COMMERCIAL.md).
