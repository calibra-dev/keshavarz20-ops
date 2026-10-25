#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out="inputs/Calibra-Dashboard-1.8.15-City-Catalog-QA-Fixed.zip"
cat qa1815/zip.parts/part*.b64 | base64 -d > "$out"
echo "14518a349c132ae903bfbf07b5fc52d674bd69f176ebd8878bf9bf9c1ba2ef29  $out" | sha256sum -c -
unzip -t "$out" | tail -1
echo "Restored exact user-supplied 1.8.15 ZIP to $out"
