# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: awaiting_elsewhere (P-08, notification).

**Reinterpreted in V2.** V1's "cross-session suspension" was a bright FM
A4-E5 bell pair with no clear scene. V2 reads the semantic as "somewhere else
needs you" (another session is waiting): a low-pressure E4 -> A4 rise, quieter
than the rest of the notification class, with extra room/tail to imply "over
there", never an alarm.

  python scripts/sounds_v2/gen_awaiting_elsewhere.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "awaiting_elsewhere"
INVENTORY_ID = "P-08"
CLASS = "notification"
TARGET_MS = 390
EVENTS = [
    ("E3", 0, 330, 0.20, "SINE", "NOTIF_SOFT"),
    ("E4", 0, 160, 0.60, "TRIANGLE", "NOTIF"),
    ("A4", 135, 210, 0.55, "MARIMBA", "NOTIF_SOFT"),
]
FX = {
    "lowpass_hz": 6200.0,
    "reverb_ms": 270.0,
    "reverb_wet": 0.25,
    "sat_drive": 1.15,
    "rms_offset_db": -1.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
