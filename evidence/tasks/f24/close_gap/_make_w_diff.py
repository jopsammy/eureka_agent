# -*- coding: utf-8 -*-
"""W3/W6/W7 改后 vs presnap 快照的逐文件 diff（证据落 close_gap/w_batch_B_diff.txt）。"""
from __future__ import annotations

import difflib
import os

ROOT = r"D:\eureka_agent"
SNAP = os.path.join(ROOT, "test_reports", "f24", "close_gap", "presnap")
OUT = os.path.join(ROOT, "test_reports", "f24", "close_gap", "w_batch_B_diff.txt")

PAIRS = [
    ("modules__", "test_u0_timing.py",
     os.path.join(ROOT, "modules", "模块0_核适配层", "test_u0_timing.py")),
    ("tests__integration__", "test_gn004_chain.py",
     os.path.join(ROOT, "tests", "integration", "test_gn004_chain.py")),
    ("tests__integration__", "test_fault_injection.py",
     os.path.join(ROOT, "tests", "integration", "test_fault_injection.py")),
]


def find_snap(suffix: str) -> str:
    for name in os.listdir(SNAP):
        if name.endswith(suffix):
            return os.path.join(SNAP, name)
    raise FileNotFoundError(suffix)


with open(OUT, "w", encoding="utf-8") as out:
    for prefix, suffix, current in PAIRS:
        snap = find_snap(suffix)
        a = open(snap, encoding="utf-8", errors="replace").read().splitlines(keepends=True)
        b = open(current, encoding="utf-8", errors="replace").read().splitlines(keepends=True)
        out.write(f"===== {current} =====\n")
        out.write(f"snap: {snap}\n")
        out.write(f"snap_lines={len(a)} current_lines={len(b)}\n\n")
        out.writelines(difflib.unified_diff(a, b, fromfile="presnap", tofile="current", n=2))
        out.write("\n\n")
print("wrote", OUT)
