# -*- coding: utf-8 -*-
"""Per-sound f35 V4 candidate generator: decision_submitted (FROZEN -> V3 bytes).

One of the 8 frozen cues. It reuses the V3 core and the V3 SPEC byte-for-byte;
``enrich_frozen_row`` only augments the manifest row, never the WAV.

  python scripts/sounds_v4/gen_decision_submitted.py --out <dir>
"""
from __future__ import annotations

import argparse
import json
import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import build_row_v3  # noqa: E402
from soundscape_core_v4 import enrich_frozen_row  # noqa: E402
from sounds_v3.gen_decision_submitted import SPEC  # noqa: E402

SOUND_ID = "decision_submitted"


def generate(out_dir: str) -> dict:
    return enrich_frozen_row(build_row_v3(SPEC, out_dir), out_dir)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    row = generate(args.out)
    print(json.dumps({"out": args.out, "id": row["id"], "asset": row["asset"], "sha256": row["sha256"]}, ensure_ascii=False))
