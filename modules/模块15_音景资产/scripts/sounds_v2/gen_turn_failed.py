# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: turn_failed (P-04, error).

V1 -> V2: the E3-A3-E3 FM triple becomes a grounded E3 -> A2 -> E2 descent
(triangle + marimba) over an E2 body, with tanh weight and a 4.5kHz lowpass.
The lowest-register cue in the set: serious, but warm and never a jump-scare.

  python scripts/sounds_v2/gen_turn_failed.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "turn_failed"
INVENTORY_ID = "P-04"
CLASS = "error"
TARGET_MS = 560
EVENTS = [
    ("E2", 0, 80, 0.16, "SINE", "ERROR_LOW"),
    ("E3", 0, 220, 0.82, "TRIANGLE", "ERROR"),
    ("A2", 180, 220, 0.75, "MARIMBA", "ERROR_LOW"),
    ("E2", 340, 190, 0.58, "TRIANGLE", "ERROR_LOW"),
]
FX = {
    "highpass_hz": 45.0,
    "lowpass_hz": 4500.0,
    "reverb_ms": 170.0,
    "reverb_wet": 0.17,
    "sat_drive": 1.65,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
