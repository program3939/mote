Mote now runs natively on 64-bit Windows, and the compiler is written in Mote itself.

## Installation on Windows

Requires 64-bit Windows 10 or 11 and [LLVM 18.1.8](https://github.com/llvm/llvm-project/releases/tag/llvmorg-18.1.8) (`LLVM-18.1.8-win64.exe`). Python, Visual Studio, a Windows SDK or WSL are not needed.

Download `mote-2.1-windows.zip` below, unpack it and open a terminal in the folder `mote-2.1`:

```
.\mote -e "sum x<10: x*x"
.\mote run check.mo
```

## Installation on Linux

Requires Linux on x86-64 as well as clang and lld in version 18. Python is no longer needed.

```
sudo apt install clang lld
wget https://github.com/program3939/mote/releases/download/v2.1/mote-2.1-linux.tar.gz
tar xzf mote-2.1-linux.tar.gz && cd mote-2.1
./mote -e 'sum x<10: x*x'
./mote run check.mo
```

Both packages passed the complete test suite, on Windows 11 and on Ubuntu 24.04. The test suite and the version of the compiler in Python are in the source code.

## New

- Windows programs are ordinary `.exe` files that import nothing but `kernel32.dll`
- `mote` is a single program on both systems that compiles itself, the version in Python remains as the reference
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
