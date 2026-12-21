# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: turn_complete (P-01, notification).

V1 -> V2: E5-A5 marimba kept, but given a low SINE pad and a soft B5 fifth so
the ending is full and rounded; longer reverb makes it a gentle "done" rather
than a ping.

  python scripts/sounds_v2/gen_turn_complete.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "turn_complete"
INVENTORY_ID = "P-01"
CLASS = "notification"
TARGET_MS = 460
EVENTS = [
    ("E4", 0, 420, 0.30, "SINE", "NOTIF_SOFT"),
    ("E5", 0, 150, 0.80, "MARIMBA", "NOTIF"),
    ("A5", 130, 210, 0.85, "MARIMBA", "NOTIF"),
    ("B5", 140, 200, 0.32, "TRIANGLE", "NOTIF_SOFT"),
]
FX = {"lowpass_hz": 6000.0, "reverb_ms": 210.0, "reverb_wet": 0.20}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
