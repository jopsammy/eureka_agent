# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: madoka_engage (O-01, operation).

V2 -> V3: intent kept. Only a very light unification pass: V3 slow attack and a
slightly darker 7.2kHz lowpass tame the marimba finish; the E4-A4-E5 rise and
the sub-octave body are unchanged.

  python scripts/sounds_v3/gen_madoka_engage.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "madoka_engage"
INVENTORY_ID = "O-01"
CLASS = "operation"
TARGET_MS = 360
EVENTS = [
    ("E3", 0, 45, 0.20, "SINE", "OP_BODY"),
    ("E4", 0, 75, 0.80, "TRIANGLE", "OP"),
    ("A4", 62, 75, 0.85, "TRIANGLE", "OP"),
    ("E5", 124, 190, 0.90, "MARIMBA", "OP"),
]
FX = {"lowpass_hz": 7200.0, "reverb_ms": 75.0, "reverb_wet": 0.09, "sat_drive": 1.08}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
