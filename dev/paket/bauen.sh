#!/bin/sh
# builds the download package from the committed state: dev/paket/bauen.sh VERSION TARGETDIR
set -eu
v=$1; mkdir -p "$2"; o=$(cd "$2" && pwd); r=$(cd "$(dirname "$0")/../.." && pwd); d=$(mktemp -d); p=$d/mote-$v; mkdir -p "$p/beispiele"
git -C "$r" archive HEAD mote parse.py infer.py rect.py gen.py kernel.py lanes.py rt.c SPEC.md LICENSE.md KOMMERZIELL.md NOTICE.md lib docs/ANLEITUNG.md docs/AUFBAU.md tests | tar x -C "$p"
git -C "$r" archive HEAD dev/pairs | tar x -C "$d"; cp "$d"/dev/pairs/*.mo "$p/beispiele/"; git -C "$r" show HEAD:dev/paket/README.md > "$p/README.md"
sed -i 's/, siehe \[MESSEN.md\](MESSEN.md#korrektheit-prüfen)/: `python3 tests\/run.py stress minor gen`/; s/ mit Tabellen aus `dev\/mathtab.py`/ mit festen Tabellen/' "$p/docs/AUFBAU.md"
sed -i 's/ Hinweise zu fremden Vorlagen stehen in \[DRITTE.md\](DRITTE.md)\.//' "$p/NOTICE.md"
tar c -C "$d" --sort=name --owner=0 --group=0 --numeric-owner --mtime="$(git -C "$r" log -1 --format=%cI)" "mote-$v" | gzip -9n > "$o/mote-$v.tar.gz"
rm -rf "$d"; ls -l "$o/mote-$v.tar.gz"; sha256sum "$o/mote-$v.tar.gz"
