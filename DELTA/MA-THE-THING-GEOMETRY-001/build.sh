#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out="${1:-out}"
mkdir -p "$out"
cc -O2 -Wall -Wextra main.c geometry.S -lm -o "$out/the_thing.exec"
"$out/the_thing.exec" --test
"$out/the_thing.exec" 3 4 0 > "$out/example.txt"
"${ZIG:-zig}" cc -target x86_64-windows-gnu -O2 main.c geometry.S -o "$out/the_thing.exe"
file "$out/the_thing.exec" "$out/the_thing.exe"
(cd "$out" && sha256sum the_thing.exec the_thing.exe > SHA256SUMS)
