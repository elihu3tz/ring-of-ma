#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
packdir="$root/DELTA/MA-MARS-CORE-PACK-001"
pack="$packdir/mars-core.pack"
idx="$packdir/mars-core.idx"
expected=407ce8b33c515227dd20a32fb97a9367023f9e5fd4956ca2eaf4cdc5f6c0eb54
if command -v sha256sum >/dev/null 2>&1; then
  actual=$(sha256sum "$pack" | awk '{print $1}')
else
  actual=$(shasum -a 256 "$pack" | awk '{print $1}')
fi
[ "$actual" = "$expected" ]
[ "$(git hash-object "$pack")" = 53b7712e8e9293cc176eb74045892077c63f60d8 ]
[ "$(git hash-object "$idx")" = 8fa1a8c7a52ac370b8d147e371d68286ad98e2e5 ]
[ "$(git hash-object "$packdir/gitbee-home.json")" = 9b20241d93c5e48ccf7712860e6adbdc3ec8064c ]
git verify-pack -v "$idx"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git init --bare -q "$tmp/core.git"
git --git-dir="$tmp/core.git" index-pack --stdin < "$pack"
for oid in 13f6b20193b2e5d93ce29ff2da58ef11b885430b 3bc631898af99f615b55513f2746a9c94611c682 479e7b3e84a5f913b0c80d897493f4d5a5a4abcc e4412ea168885386ad64e67bb7c188058b1cc61a b4afbde816791cc1eb41321db2449f3e50d72535; do
  [ "$(git --git-dir="$tmp/core.git" cat-file -t "$oid")" = blob ]
  [ "$(git --git-dir="$tmp/core.git" cat-file blob "$oid" | git hash-object --stdin)" = "$oid" ]
done
mkdir -p "$root/LOCAL/godot"
core="$root/LOCAL/godot/mars-core-result.json"
git --git-dir="$tmp/core.git" cat-file blob 13f6b20193b2e5d93ce29ff2da58ef11b885430b > "$core"
if [ -n "${GITHUB_ENV:-}" ]; then
  printf 'MA_CORE_PACK=%s\nMA_CORE_SHA256=%s\nMA_CORE_RESULT=%s\n' "$pack" "$expected" "$core" >> "$GITHUB_ENV"
fi
printf 'MA CORE TARGET VERIFIED | %s | GitBee residence | five blobs\n' "$expected"
