# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: decision_submitted (O-07, operation).

V1 -> V2: E5-A5 marimba confirmation with an E4 body; the same upward
"submitted" gesture, now rounder and slightly longer-tailed.

  python scripts/sounds_v2/gen_decision_submitted.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "decision_submitted"
INVENTORY_ID = "O-07"
CLASS = "operation"
TARGET_MS = 210
EVENTS = [
    ("E4", 0, 40, 0.16, "SINE", "OP_BODY"),
    ("E5", 0, 85, 0.88, "MARIMBA", "OP"),
    ("A5", 72, 120, 0.92, "MARIMBA", "OP"),
]
FX = {"lowpass_hz": 7600.0, "reverb_ms": 80.0, "reverb_wet": 0.10}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
