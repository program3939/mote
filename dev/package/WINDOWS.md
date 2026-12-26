# Mote 2.1 for Windows

Mote is a standalone, general-purpose programming language with three goals: few tokens, little hardware, high speed. The compiler is written in Mote itself and produces ordinary `.exe` files that need nothing but Windows.

## Requirements

- 64-bit Windows 10 or 11 on an Intel or AMD processor
- [LLVM 18.1.8](https://github.com/llvm/llvm-project/releases/tag/llvmorg-18.1.8), file `LLVM-18.1.8-win64.exe`

Python, Visual Studio, a Windows SDK or WSL are not needed. LLVM turns the output of the compiler into machine code and is only needed for compiling, not for running the finished programs. Mote looks for `clang.exe` in this order:

1. path in the environment variable `MOTE_CC`
2. `llvm\bin` in the folder of `mote.exe`
3. `PATH`
4. `C:\Program Files\LLVM\bin`

## First steps

Unpack the archive, open a terminal in the folder `mote-2.1` and try:

```
.\mote -e "sum x<10: x*x"                           run a one-liner
.\mote run examples\life.mo                         compile and run
.\mote build examples\life.mo -o life.exe           create a standalone program
.\mote run check.mo                                 check the installation, half a minute
```

If you add the folder to `PATH`, `mote` works everywhere. The first start takes a few seconds longer, because the runtime is compiled once and then kept in the temporary folder.

| Option | Effect |
|---|---|
| `-o file` | name of the generated program |
| `--small` | optimise for size instead of speed |
| `--cpu name` | target processor, the default is the current one (`native`) |
| `--target triple` | other platform, for example `x86_64-unknown-linux-gnu` |
| `--ir file` | save the generated LLVM IR |

If a program is meant for other machines, use `--cpu x86-64-v3` or `--cpu x86-64`. Otherwise it uses instructions that may be missing there.

**One-liners.** `cmd.exe` and PowerShell need double quotes around the program, single quotes only work in PowerShell. If the program contains double quotes itself, a file is easier. In `cmd.exe`, `%name%` is replaced by an environment variable even inside quotes.

**Text.** Source files, input and output are UTF-8. Lines may end with LF or CR LF, output always ends lines with LF.

## Contents

| Path | Contents |
|---|---|
| `mote.exe` | the compiler |
| `rt.c` `lib\` | runtime and modules `big`, `json`, `md5`, both have to stay next to `mote.exe` |
| `docs\GUIDE.md` | introduction to the language with verified examples |
| `docs\ARCHITECTURE.md` | compiler, memory management, optimisations |
| `SPEC.md` | complete language description on one page |
| `examples\` | 30 everyday programs with their expected output |
| `check.mo` | compiles all examples and compares their output |
| `self\` | source code of the compiler in Mote |

The compiler builds itself: `.\mote build self\mote.mo -o new.exe`.

## Limits

- Threads, networking, regular expressions, random numbers and separate compilation of modules are not available.
- Access through `nil` crashes the program with exit code 0xC0000005, without a message giving the line number.
- Integers wrap at 64 bits, without a message.
- Programs need the addresses from 4 to 40 GB. With the usual settings of Windows they are always free. If address randomisation with high entropy is forced for a single program (Exploit protection), some starts end with the message `address range is not free`. With "Do not allow stripped images" the program does not start.
- Paths are limited to 260 characters.
- Virus scanners may report small unsigned programs. Microsoft Defender did not report any in the tests.
- AVX-512 has not been tested on Windows. Only x86-64 is supported, not ARM.
- The compiler is young, silent errors are possible. Mote is not meant for production use.

## License

Mote is free for private and other noncommercial purposes, including schools, universities, charitable organisations and government institutions. **Companies and self-employed people need a paid license.** This also applies to programs compiled with Mote, because they contain parts of the runtime.

- License text: [PolyForm Noncommercial License 1.0.0](LICENSE.md)
- Commercial use and requests: [COMMERCIAL.md](COMMERCIAL.md)

The source code is publicly visible, but because of this restriction Mote is not open source software in the usual sense.
