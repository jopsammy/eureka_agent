# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: root_pacing (P-12, notification).

Feedback: sound/feel were ideal — only compress the duration. V3 keeps the exact
semantic pattern (E3 heartbeat double-click -> A3 -> E4) and the timbres, but
speeds it up (600ms -> 460ms) and dries the room a touch, so it is shorter and
cleaner without changing the gesture.

  python scripts/sounds_v3/gen_root_pacing.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "root_pacing"
INVENTORY_ID = "P-12"
CLASS = "notification"
TARGET_MS = 460
EVENTS = [
    ("E3", 0, 100, 0.55, "SINE", "NOTIF"),
    ("E3", 120, 100, 0.50, "SINE", "NOTIF"),
    ("A3", 235, 130, 0.60, "TRIANGLE", "NOTIF"),
    ("E4", 335, 105, 0.65, "MARIMBA", "NOTIF_SOFT"),
]
FX = {
    "lowpass_hz": 5400.0,
    "reverb_ms": 170.0,
    "reverb_wet": 0.16,
    "sat_drive": 1.12,
    "fade_out_ms": 36.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
