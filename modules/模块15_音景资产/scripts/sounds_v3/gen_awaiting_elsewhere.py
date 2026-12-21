# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: awaiting_elsewhere (P-08, notification).

Feedback: the head was still electric and the tail needed rounding. V3 softens
the E4 -> A4 call with a 12ms attack, a 5.0kHz lowpass and a mild 950Hz peaking
cut (de-nasal), adds a longer rounded reverb (230ms / 20%), and keeps it quieter
than the class (-1.0dB). "Someone over there needs you", softly.

  python scripts/sounds_v3/gen_awaiting_elsewhere.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "awaiting_elsewhere"
INVENTORY_ID = "P-08"
CLASS = "notification"
TARGET_MS = 400
EVENTS = [
    ("E3", 0, 360, 0.22, "SINE", "NOTIF_SOFT"),
    ("E4", 0, 180, 0.58, "TRIANGLE", "NOTIF"),
    ("A4", 145, 230, 0.55, "MARIMBA", "NOTIF_SOFT"),
]
FX = {
    "lowpass_hz": 5000.0,
    "reverb_ms": 230.0,
    "reverb_wet": 0.20,
    "sat_drive": 1.05,
    "peaking": [[950.0, -2.5, 1.0]],
    "rms_offset_db": -1.0,
    "fade_out_ms": 46.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
