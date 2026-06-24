#!/usr/bin/env bash
# Reassemble split files after cloning from GitHub.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"

reassemble() {
  local parts_dir="$1"
  local dest="$2"
  if [[ ! -d "$parts_dir" ]]; then
    echo "Missing parts directory: $parts_dir" >&2
    return 1
  fi
  cat "$parts_dir"/part_* > "$dest"
  echo "Reassembled $dest ($(wc -c < "$dest" | tr -d ' ') bytes)"
}

reassemble "$ROOT/il2cpp_dump/script.json.parts" "$ROOT/il2cpp_dump/script.json"
reassemble "$ROOT/il2cpp_dump/il2cpp.h.parts" "$ROOT/il2cpp_dump/il2cpp.h"
reassemble "$ROOT/Polytopia.app.zip.parts" "$ROOT/Polytopia.app.zip"
echo "To extract: unzip -q Polytopia.app.zip"
