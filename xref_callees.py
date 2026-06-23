#!/usr/bin/env python3
"""List ARM64 BL callees inside an IL2CPP function by RVA range.

Usage:
  python3 xref_callees.py 0x2D4F6C0              # until next symbol
  python3 xref_callees.py 0x2D4F6C0 0x2D500E0    # explicit end
"""
from __future__ import annotations

import json
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "reverse_engineering/GameAssembly_arm64.dylib"
SCRIPT = ROOT / "reverse_engineering/il2cpp_dump/script.json"


def load_methods() -> list[dict]:
    with open(SCRIPT) as f:
        return sorted(json.load(f)["ScriptMethod"], key=lambda m: m["Address"])


def sym(addr: int, methods: list[dict]) -> str:
    prev = [m for m in methods if m["Address"] <= addr]
    return prev[-1]["Name"] if prev else f"?@{addr:#x}"


def next_addr(start: int, methods: list[dict]) -> int:
    for m in methods:
        if m["Address"] > start:
            return m["Address"]
    return start + 0x5000


def callees(start: int, end: int, methods: list[dict], data: bytes) -> Counter[str]:
    counts: Counter[str] = Counter()
    for off in range(start, min(end, len(data) - 4), 4):
        insn = struct.unpack_from("<I", data, off)[0]
        if (insn >> 26) != 0b100101:
            continue
        imm = insn & 0x3FFFFFF
        if imm & 0x2000000:
            imm -= 0x4000000
        dest = off + (imm << 2)
        counts[sym(dest, methods)] += 1
    return counts


def main() -> int:
    if not SCRIPT.is_file() or not BIN.is_file():
        print("Missing dump or binary. Run ./run_il2cpp_dump.sh first.", file=sys.stderr)
        return 1

    start = int(sys.argv[1], 0)
    methods = load_methods()
    end = int(sys.argv[2], 0) if len(sys.argv) > 2 else next_addr(start, methods)
    data = BIN.read_bytes()

    print(f"Callees in {start:#x}..{end:#x} ({sym(start, methods)}):\n")
    for name, count in callees(start, end, methods, data).most_common():
        print(f"  {count:3d}  {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
