#!/bin/sh
# Runs quine.blood and proves its output is byte-identical to its source.
set -eu
cd "$(dirname "$0")"
out=$(mktemp)
trap 'rm -f "$out"' EXIT
blood run quine.blood > "$out"
cat "$out"
cmp quine.blood "$out"
echo "quine: $(wc -c < "$out" | tr -d ' ') bytes, sha256 $(shasum -a 256 < "$out" | cut -d' ' -f1)"
