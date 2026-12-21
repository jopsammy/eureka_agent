# -*- coding: utf-8 -*-
"""Per-sound f35 generator: `subagent_terminal` (P-06, notification).

Owns only this sound's parameters; the audio pipeline lives in
`scripts/soundscape_core.py`. Standalone use:

  python scripts/sounds/gen_subagent_terminal.py --out <dir>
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

SOUND_ID = 'subagent_terminal'
INVENTORY_ID = 'P-06'
CLASS = 'notification'
TARGET_MS = 250
NOTES = [
    ('E5', 80, 0.9, 'MARIMBA', 'MALLET'),
    ('A5', 120, 1.0, 'MARIMBA', 'MALLET'),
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
