# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: decision_submitted (O-07, operation).

Feedback: V2's decision_submitted was almost identical to action_success. V3
differentiates them by gesture: this one is a **descending E5 -> A4 marimba
settle** ("confirmed / locked"), while action_success stays a light ascending
E5 -> A5 ("generic success"). No pad, short operation tail.

  python scripts/sounds_v3/gen_decision_submitted.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "decision_submitted"
INVENTORY_ID = "O-07"
CLASS = "operation"
TARGET_MS = 175
EVENTS = [
    ("E4", 0, 40, 0.14, "SINE", "OP_BODY"),
    ("E5", 0, 85, 0.86, "MARIMBA", "OP"),
    ("A4", 55, 110, 0.80, "MARIMBA", "OP"),
]
FX = {
    "lowpass_hz": 6000.0,
    "reverb_ms": 50.0,
    "reverb_wet": 0.07,
    "sat_drive": 1.10,
    "fade_out_ms": 26.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
