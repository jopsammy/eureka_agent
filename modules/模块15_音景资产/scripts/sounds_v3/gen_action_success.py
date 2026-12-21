# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: action_success (O-09, operation).

Feedback: #7 and #10 had become the same. V3 keeps action_success as the
**generic light ascending** E5 -> A5 marimba (lighter than #7's descending
settle), shorter (170ms) and drier so "success" is a small pleasant lift.

  python scripts/sounds_v3/gen_action_success.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "action_success"
INVENTORY_ID = "O-09"
CLASS = "operation"
TARGET_MS = 170
EVENTS = [
    ("E4", 0, 35, 0.12, "SINE", "OP_BODY"),
    ("E5", 0, 80, 0.78, "MARIMBA", "OP"),
    ("A5", 62, 95, 0.70, "MARIMBA", "OP"),
]
FX = {
    "lowpass_hz": 6500.0,
    "reverb_ms": 50.0,
    "reverb_wet": 0.07,
    "sat_drive": 1.05,
    "fade_out_ms": 24.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
