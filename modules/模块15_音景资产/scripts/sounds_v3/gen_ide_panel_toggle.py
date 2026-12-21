# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: ide_panel_toggle (O-06, operation).

Feedback: V2 was too long and not clean. V3 redoes it inside the V1 ~80ms
envelope (85ms): a rounded A4 triangle with a tiny A3 body, 30ms/3.5% reverb,
no long tail. Clean and dry, like a soft seat.

  python scripts/sounds_v3/gen_ide_panel_toggle.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "ide_panel_toggle"
INVENTORY_ID = "O-06"
CLASS = "operation"
TARGET_MS = 85
EVENTS = [
    ("A3", 0, 25, 0.10, "SINE", "OP_BODY"),
    ("A4", 0, 70, 0.85, "TRIANGLE", "OP_SHORT"),
]
FX = {
    "lowpass_hz": 6000.0,
    "reverb_ms": 30.0,
    "reverb_wet": 0.035,
    "sat_drive": 1.05,
    "fade_out_ms": 20.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
