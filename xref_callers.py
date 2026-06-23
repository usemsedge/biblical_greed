#!/usr/bin/env python3
"""Find ARM64 BL callers of an IL2CPP method by RVA.

Usage:
  python3 xref_callers.py 0x2D4F6C0
  python3 xref_callers.py 0x2D500E0   # MapRenderer$$Refresh
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "reverse_engineering/GameAssembly_arm64.dylib"
SCRIPT = ROOT / "reverse_engineering/il2cpp_dump/script.json"
SCAN_BYTES = 72 * 1024 * 1024


def load_methods() -> list[dict]:
    with open(SCRIPT) as f:
        return sorted(json.load(f)["ScriptMethod"], key=lambda m: m["Address"])


def sym(addr: int, methods: list[dict]) -> str:
    prev = [m for m in methods if m["Address"] <= addr]
    return prev[-1]["Name"] if prev else f"?@{addr:#x}"


def find_callers(target: int, data: bytes) -> list[int]:
    callers: list[int] = []
    limit = min(len(data) - 4, SCAN_BYTES)
    for off in range(0, limit, 4):
        insn = struct.unpack_from("<I", data, off)[0]
        if (insn >> 26) != 0b100101:
            continue
        imm = insn & 0x3FFFFFF
        if imm & 0x2000000:
            imm -= 0x4000000
        if off + (imm << 2) == target:
            callers.append(off)
    return callers


def main() -> int:
    if not SCRIPT.is_file() or not BIN.is_file():
        print("Missing dump or binary. Run ./run_il2cpp_dump.sh first.", file=sys.stderr)
        return 1

    target = int(sys.argv[1], 0) if len(sys.argv) > 1 else 0x2D4F6C0
    methods = load_methods()
    data = BIN.read_bytes()

    print(f"Callers of {target:#x} ({sym(target, methods)}):\n")
    for off in find_callers(target, data):
        print(f"  {off:#x}  in  {sym(off, methods)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
