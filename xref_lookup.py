#!/usr/bin/env python3
"""Resolve IL2CPP RVAs to symbol names via script.json.

Usage:
  python3 xref_lookup.py 0x2D4F6C0
  python3 xref_lookup.py 0x2CDC5DC 0x2D500E0
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "reverse_engineering/il2cpp_dump/script.json"


def load_methods() -> list[dict]:
    with open(SCRIPT) as f:
        return sorted(json.load(f)["ScriptMethod"], key=lambda m: m["Address"])


def lookup(addr: int, methods: list[dict]) -> str:
    prev = [m for m in methods if m["Address"] <= addr]
    return prev[-1]["Name"] if prev else f"?@{addr:#x}"


def main() -> int:
    if not SCRIPT.is_file():
        print(f"Missing {SCRIPT}. Run ./run_il2cpp_dump.sh first.", file=sys.stderr)
        return 1

    methods = load_methods()
    addrs = [int(a, 0) for a in sys.argv[1:]] or [0x2D4F6C0]

    for addr in addrs:
        print(f"{addr:#x} -> {lookup(addr, methods)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
