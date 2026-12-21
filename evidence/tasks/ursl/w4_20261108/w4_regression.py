# -*- coding: utf-8 -*-
"""W4-URSL regression: existing module3 undo suite (no live / no dev)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
TARGETS = [
    "modules/模块3_控制面闸门/test_undo_semantics_boundary.py",
    "modules/模块3_控制面闸门/test_undo_semantics_compiler.py",
    "modules/模块3_控制面闸门/test_undo_semantics_contract.py",
    "modules/模块3_控制面闸门/test_undo_semantics_orchestrator.py",
    "modules/模块3_控制面闸门/test_undo_semantics_receipt.py",
    "modules/模块3_控制面闸门/test_undo_semantics_transport.py",
    "modules/模块3_控制面闸门/test_undo_semantics_p2b.py",
]


def main() -> int:
    args = ["-q", *[str(ROOT / target) for target in TARGETS]]
    print("PROGRESS " + str(args), flush=True)
    return int(pytest.main(args))


if __name__ == "__main__":
    sys.exit(main())
