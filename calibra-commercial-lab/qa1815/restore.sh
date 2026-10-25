#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out="inputs/Calibra-Dashboard-1.8.15-City-Catalog.zip"
cat qa1815/zip.parts/part*.b64 | base64 -d > "$out"
echo "a781622bd6f840eeb30e93305917a2ed9362ecc7a73d54aa1dc20fa26bc52f7f  $out" | sha256sum -c -
unzip -t "$out" | tail -1
echo "Restored exact user-supplied 1.8.15 ZIP to $out"
