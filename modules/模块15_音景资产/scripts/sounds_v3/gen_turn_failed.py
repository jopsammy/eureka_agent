# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: turn_failed (P-04, error).

Feedback: direction right, but nasal. V3 keeps the lowest-register
E3 -> A2 -> E2 descent but de-nasals it (-4dB / Q1 cut at 950Hz, 4.0kHz
lowpass) and adds a firmer E2 body. Serious, warm, never a jump-scare.

  python scripts/sounds_v3/gen_turn_failed.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "turn_failed"
INVENTORY_ID = "P-04"
CLASS = "error"
TARGET_MS = 550
EVENTS = [
    ("E2", 0, 90, 0.20, "SINE", "ERROR_LOW"),
    ("E3", 0, 230, 0.82, "TRIANGLE", "ERROR"),
    ("A2", 180, 230, 0.72, "MARIMBA", "ERROR_LOW"),
    ("E2", 340, 190, 0.55, "TRIANGLE", "ERROR_LOW"),
]
FX = {
    "lowpass_hz": 4000.0,
    "reverb_ms": 140.0,
    "reverb_wet": 0.14,
    "sat_drive": 1.45,
    "peaking": [[950.0, -4.0, 1.0]],
    "fade_out_ms": 48.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
