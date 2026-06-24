#!/usr/bin/env bash
# Split files over GitHub's 100MB limit into 90MB parts for upload.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
CHUNK_SIZE=$((90 * 1024 * 1024))

split_file() {
  local src="$1"
  local parts_dir="${src}.parts"
  mkdir -p "$parts_dir"
  rm -f "$parts_dir"/*
  split -b "$CHUNK_SIZE" -d -a 3 "$src" "$parts_dir/part_"
  local count
  count=$(ls -1 "$parts_dir"/part_* | wc -l | tr -d ' ')
  echo "$count" > "$parts_dir/MANIFEST"
  echo "Split $src -> $parts_dir ($count parts)"
}

split_file "$ROOT/il2cpp_dump/script.json"
split_file "$ROOT/il2cpp_dump/il2cpp.h"
# zip Polytopia.app first: ditto -c -k --sequesterRsrc --keepParent /path/to/Polytopia.app Polytopia.app.zip
# split_file "$ROOT/Polytopia.app.zip"
