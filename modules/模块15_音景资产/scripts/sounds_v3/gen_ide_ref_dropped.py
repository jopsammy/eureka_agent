# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: ide_ref_dropped (O-04, operation).

Feedback: #5 drag -> #4 drop in quick succession sounded bloated. V3 trims the
low body gain/length, shortens the tail (140ms) and reverb (45ms/6%) so the
"place" cue stays light and does not stack. The A4-E5 marimba gesture is kept.

  python scripts/sounds_v3/gen_ide_ref_dropped.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "ide_ref_dropped"
INVENTORY_ID = "O-04"
CLASS = "operation"
TARGET_MS = 140
EVENTS = [
    ("A3", 0, 35, 0.10, "SINE", "OP_BODY"),
    ("A4", 0, 60, 0.82, "MARIMBA", "OP"),
    ("E5", 45, 85, 0.90, "MARIMBA", "OP"),
]
FX = {
    "lowpass_hz": 6500.0,
    "reverb_ms": 45.0,
    "reverb_wet": 0.06,
    "sat_drive": 1.05,
    "fade_out_ms": 22.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
