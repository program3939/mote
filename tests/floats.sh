#!/bin/sh
# number conversion of the runtime against libc: 300000 random values printed, parsed and rounded
d=$(mktemp -d); h=$(cd "$(dirname "$0")/.." && pwd)
sed 's/^__asm__(".globl _start/__asm__(".globl zz_start/; s/\\n_start: mov/\\nzz_start: mov/' "$h/rt.c" > "$d/rt_test.c"; cp "$h/tests/floats.c" "$d/"
clang -O1 -fno-builtin -static -no-pie -w -fno-strict-aliasing "$d/floats.c" -lm -o "$d/t" && "$d/t"
