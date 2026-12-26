#!/bin/sh
# builds the download package from the committed state: dev/package/build.sh VERSION TARGETDIR
set -eu
v=$1; mkdir -p "$2"; o=$(cd "$2" && pwd); r=$(cd "$(dirname "$0")/../.." && pwd); d=$(mktemp -d); p=$d/mote-$v; mkdir -p "$p/examples"
git -C "$r" archive HEAD mote parse.py infer.py rect.py gen.py kernel.py lanes.py rt.c self SPEC.md LICENSE.md COMMERCIAL.md NOTICE.md lib docs/GUIDE.md docs/ARCHITECTURE.md tests | tar x -C "$p"
git -C "$r" archive HEAD dev/pairs | tar x -C "$d"; cp "$d"/dev/pairs/*.mo "$p/examples/"; git -C "$r" show HEAD:dev/package/README.md > "$p/README.md"
sed -i 's/, see \[BENCHMARKS.md\](BENCHMARKS.md#checking-correctness)/: `python3 tests\/run.py stress minor gen`/; s/ with tables from `dev\/mathtab.py`/ with fixed tables/' "$p/docs/ARCHITECTURE.md"
sed -i 's/ Notes on third-party originals are in \[THIRD_PARTY.md\](THIRD_PARTY.md)\.//' "$p/NOTICE.md"
tar c -C "$d" --sort=name --owner=0 --group=0 --numeric-owner --mtime="$(git -C "$r" log -1 --format=%cI)" "mote-$v" | gzip -9n > "$o/mote-$v.tar.gz"
rm -rf "$d"; ls -l "$o/mote-$v.tar.gz"; sha256sum "$o/mote-$v.tar.gz"
