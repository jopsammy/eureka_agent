# -*- coding: utf-8 -*-
"""Per-sound f35 generator: `connection_restored` (P-05, notification).

Owns only this sound's parameters; the audio pipeline lives in
`scripts/soundscape_core.py`. Standalone use:

  python scripts/sounds/gen_connection_restored.py --out <dir>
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

SOUND_ID = 'connection_restored'
INVENTORY_ID = 'P-05'
CLASS = 'notification'
TARGET_MS = 450
NOTES = [
    ('A3', 120, 0.8, 'TRIANGLE', 'PLUCK'),
    ('E4', 120, 0.9, 'TRIANGLE', 'PLUCK'),
    ('A4', 120, 1.0, 'TRIANGLE', 'PLUCK'),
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
