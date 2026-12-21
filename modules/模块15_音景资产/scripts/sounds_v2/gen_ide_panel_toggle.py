# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: ide_panel_toggle (O-06, operation).

V1 -> V2: a single rounded A4 triangle with an A3 body; the panel change feels
like a soft wooden "seat" instead of a beep.

  python scripts/sounds_v2/gen_ide_panel_toggle.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "ide_panel_toggle"
INVENTORY_ID = "O-06"
CLASS = "operation"
TARGET_MS = 130
EVENTS = [
    ("A3", 0, 35, 0.16, "SINE", "OP_BODY"),
    ("A4", 0, 95, 0.85, "TRIANGLE", "OP"),
]
FX = {"lowpass_hz": 7600.0, "reverb_ms": 70.0, "reverb_wet": 0.08}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
