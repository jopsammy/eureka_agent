# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: connection_lost (P-05a, notification).

V1 -> V2: the E4-A3-E3 descent is kept but underpinned by an E3 pad and
finished with a marimba landing; it reads as "connection slipped" rather than
a hard alarm.

  python scripts/sounds_v2/gen_connection_lost.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "connection_lost"
INVENTORY_ID = "P-05"
CLASS = "notification"
TARGET_MS = 520
EVENTS = [
    ("E3", 0, 470, 0.28, "SINE", "NOTIF_SOFT"),
    ("E4", 0, 140, 0.75, "TRIANGLE", "NOTIF"),
    ("A3", 120, 140, 0.70, "TRIANGLE", "NOTIF"),
    ("E3", 240, 190, 0.68, "MARIMBA", "NOTIF_SOFT"),
]
FX = {"lowpass_hz": 5900.0, "reverb_ms": 220.0, "reverb_wet": 0.21}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
