# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: madoka_disengage (O-02, operation).

V2 -> V3: intent kept. E5-A4-E4 descent and sub body unchanged; V3 slow attack +
darker lowpass for a soft landing.

  python scripts/sounds_v3/gen_madoka_disengage.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "madoka_disengage"
INVENTORY_ID = "O-02"
CLASS = "operation"
TARGET_MS = 330
EVENTS = [
    ("E3", 0, 45, 0.18, "SINE", "OP_BODY"),
    ("E5", 0, 75, 0.85, "TRIANGLE", "OP"),
    ("A4", 62, 75, 0.82, "TRIANGLE", "OP"),
    ("E4", 124, 170, 0.85, "MARIMBA", "OP"),
]
FX = {"lowpass_hz": 7200.0, "reverb_ms": 70.0, "reverb_wet": 0.09, "sat_drive": 1.08}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
