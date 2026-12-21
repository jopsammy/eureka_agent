# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: ide_drag_start (O-05, operation).

Feedback: the drag->drop pair sounded bloated. V3 makes drag-start the
shortest/lightest cue in the set: a single A5 SINE tick (75ms), no low body,
minimal reverb. The higher pitch also separates it from #4 drop (A4-E5 marimba)
so back-to-back playback does not pile up.

  python scripts/sounds_v3/gen_ide_drag_start.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "ide_drag_start"
INVENTORY_ID = "O-05"
CLASS = "operation"
TARGET_MS = 75
EVENTS = [
    ("A5", 0, 70, 0.80, "SINE", "OP_SHORT"),
]
FX = {
    "lowpass_hz": 6000.0,
    "reverb_ms": 35.0,
    "reverb_wet": 0.05,
    "sat_drive": 1.0,
    "fade_out_ms": 18.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
