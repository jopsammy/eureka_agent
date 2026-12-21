# -*- coding: utf-8 -*-
"""Per-sound f35 generator: `madoka_disengage` (O-02, operation).

Owns only this sound's parameters; the audio pipeline lives in
`scripts/soundscape_core.py`. Standalone use:

  python scripts/sounds/gen_madoka_disengage.py --out <dir>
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

SOUND_ID = 'madoka_disengage'
INVENTORY_ID = 'O-02'
CLASS = 'operation'
TARGET_MS = 300
NOTES = [
    ('E5', 70, 0.9, 'TRIANGLE', 'PLUCK'),
    ('A4', 70, 0.85, 'TRIANGLE', 'PLUCK'),
    ('E4', 160, 0.8, 'TRIANGLE', 'PLUCK'),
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
