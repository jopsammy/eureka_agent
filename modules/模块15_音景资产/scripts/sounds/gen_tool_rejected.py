# -*- coding: utf-8 -*-
"""Per-sound f35 generator: `tool_rejected` (P-03, error).

Owns only this sound's parameters; the audio pipeline lives in
`scripts/soundscape_core.py`. Standalone use:

  python scripts/sounds/gen_tool_rejected.py --out <dir>
"""
from __future__ import annotations

import argparse
import json
import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core import build_row

SOUND_ID = 'tool_rejected'
INVENTORY_ID = 'P-03'
CLASS = 'error'
TARGET_MS = 350
NOTES = [
    ('A3', 120, 1.0, 'FM', 'MALLET'),
    ('E3', 160, 0.9, 'FM', 'MALLET'),
]


def generate(out_dir: str) -> dict:
    return build_row(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, NOTES, out_dir)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    row = generate(args.out)
    print(json.dumps({"out": args.out, "id": row["id"], "asset": row["asset"], "sha256": row["sha256"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
