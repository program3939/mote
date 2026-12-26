#!/bin/bash
# prepares the measurements of the three test rounds: fetches the foreign benchmark collections at the measured commits,
# builds their unchanged Rust programs and creates the input data.
#
#   MOTE_TMP=/some/empty/dir dev/setup.sh [1] [2] [3]      (default: all three rounds; about 1.5 GB with build files and data)
#
# needs: git, cargo and rustc (measured with 1.97), clang 18, python3.  Afterwards:
#   MOTE_TMP=... python3 holdout/run.py mylabel 5        MOTE_TMP=... python3 holdout2/run.py mylabel 5        MOTE_TMP=... python3 holdout3/run.py mylabel 3
set -eu
S=${MOTE_TMP:?set MOTE_TMP to a directory for clones and binaries}; mkdir -p "$S"; S=$(cd "$S" && pwd); R=$(cd "$(dirname "$0")/.." && pwd)
O="-Copt-level=3 -Ctarget-cpu=native -Clto=fat -Ccodegen-units=1 -Cpanic=abort -Cstrip=symbols"; export RUSTFLAGS=-Ctarget-cpu=native; unset CARGO_TARGET_DIR || true

get() { # directory repository commit
  [ -d "$S/$1/.git" ] || git init -q "$S/$1"
  git -C "$S/$1" rev-parse -q --verify "$3^{commit}" >/dev/null || git -C "$S/$1" fetch -q --depth 1 "https://github.com/$2.git" "$3"
  [ "$(git -C "$S/$1" rev-parse -q --verify HEAD || true)" = "$3" ] || git -C "$S/$1" checkout -q "$3"; echo "source  $2 ${3:0:10}"; }
crate() { (cd "$S/$1" && shift && cargo build -q "$@" 2>/dev/null) && echo "built   $1" || { echo "FAILED  $1" >&2; exit 1; }; }

# launcher without libc that measures time and peak memory of a child process
mkdir -p "$S/d2"; sed 's/char \*a\[\] = {av\[2\], 0};/char **a = av + 2;/' "$R/v1/bench/meas.c" > "$S/d2/meas.c"
clang -O2 -nostdlib -static -fno-builtin -fno-stack-protector "$S/d2/meas.c" -o "$S/d2/meas"

round1() {
  H=hold; B=$H/benchmarks
  get $B kostya/benchmarks 83852b246c4f6342ba676d3f2eabc21c3089ef18
  get $H/plb2 attractivechaos/plb2 1181b3b83fea52ee85a66548845f8bf92e33fb67
  get $H/related_post_gen jinyus/related_post_gen 03892b352cf864acbbac76670fc574605e8b9561
  # the third binary of the JSON project needs the C library jq and is not measured
  python3 -I - "$S/$B/json/json.rs/Cargo.toml" <<'P'
import re, sys
f = sys.argv[1]; s = re.sub(r'\[\[bin\]\]\nname = "json-jq-rs"\npath = "src/json_jq.rs"\n?', '', open(f).read())
open(f, 'w').write('\n'.join(l for l in s.split('\n') if not l.startswith(('jq', 'json-query'))))
P
  for t in base64/base64 brainfuck/bf matmul/matmul primes/primes json/json; do crate $B/$t.rs --release; done
  crate $H/related_post_gen/rust --release
  cp "$S/$B/base64/base64.rs/target/release/base64" "$S/ho.base64.rust"; cp "$S/$B/brainfuck/bf.rs/target/release/bf" "$S/ho.bf.rust"
  cp "$S/$B/matmul/matmul.rs/target/release/matmul" "$S/ho.matmulk.rust"; cp "$S/$B/primes/primes.rs/target/release/primes" "$S/ho.primes.rust"
  cp "$S/$B/json/json.rs/target/release/json-value-rs" "$S/ho.jsonavg.rust"; cp "$S/$H/related_post_gen/rust/target/release/rust" "$S/ho.related.rust"
  for t in nqueen matmul sudoku bedcov; do rustc --edition 2021 $O "$S/$H/plb2/src/rust/$t.rs" -o "$S/ho.$t.rust" 2>/dev/null; echo "built   plb2/$t"; done
  # the Rust program reads this fixed path; same content as generate_json.rb of the collection, but reproducible
  [ -f /tmp/1.json ] || python3 -I - <<'P'
import json, random, string
R = random.Random(1); x = []
for _ in range(524288): x.append({'x': R.random()*-10e-30, 'y': R.random()*10e30, 'z': R.random(), 'name': ''.join(R.sample(string.ascii_lowercase, 6))+' '+str(R.randrange(10000)), 'opts': {'1': [1, True]}})
open('/tmp/1.json', 'w').write(json.dumps({'coordinates': x, 'info': 'some info'}, indent=2))
P
}
round2() {
  H=hold2
  get $H/languages bddicken/languages 48fce55eef1aab3d88cbc969ae0824d6fca31fcc
  get $H/completely-unscientific-benchmarks frol/completely-unscientific-benchmarks baeadaac61807f0049ad35b9282b0c27eeb6d104
  get $H/speed-comparison niklas-heer/speed-comparison 825e87ad49a24031e7cffa7306c86bd9f729bcd3
  get $H/SpeedTests jabbalaci/SpeedTests 3b02b668e28557ce62836e44c6043ad2feb7a911
  get $H/fib drujensen/fib 7821464c025340bd9fe14647dcd0242363f64c5f
  for t in loops hello-world fibonacci levenshtein; do crate $H/languages/$t/rust --release --bin code; cp "$S/$H/languages/$t/rust/target/release/code" "$S/h2.${t%-world}.rust"; done
  crate $H/completely-unscientific-benchmarks/rust --release; cp "$S/$H/completely-unscientific-benchmarks/rust/target/release/main-idiomatic" "$S/h2.treap.rust"
  crate $H/SpeedTests/rust --release; cp "$S/$H/SpeedTests/rust/target/release/rust" "$S/h2.munchausen.rust"
  rustc $O "$S/$H/fib/fib.rs" -o "$S/h2.fib47.rust" 2>/dev/null; rustc --edition 2021 $O "$S/$H/speed-comparison/src/leibniz.rs" -o "$S/h2.leibniz.rust" 2>/dev/null; echo "built   fib47, leibniz"
}
round3() {
  H=hold3
  get $H/LangArena kostya/LangArena f13d7cb57bae4e082a3d10ac84d9aac27459fad1
  get $H/biofast lh3/biofast 4177ef282f4e1addc5b20beb7ee2f6435806f844
  crate $H/LangArena/rust --profile max-perf
  crate $H/biofast --release --bin fqcnt_rustbio
  [ -f "$S/reads.fq" ] || python3 -I - "$S/reads.fq" <<'P'
import random, sys
R = random.Random(4)
with open(sys.argv[1], 'w') as f:
    b = ''.join(R.choice('ACGT') for _ in range(100000)); q = ''.join(chr(R.randrange(35, 74)) for _ in range(100000))
    for i in range(1500000):
        n = R.randrange(80, 152); a = R.randrange(0, 99000); f.write(f'@read{i}/1 len={n}\n{b[a:a+n]}\n+\n{q[a:a+n]}\n')
P
}
for r in ${*:-1 2 3}; do round$r; done
echo "ready: MOTE_TMP=$S"
