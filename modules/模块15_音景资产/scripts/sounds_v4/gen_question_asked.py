# -*- coding: utf-8 -*-
"""Per-sound f35 V4 candidate generator: question_asked (P-02Q, notification).

V4 action: **tail rounding**. V3 is full and natural-ish but its tail still had
a strong electric grain and did not resolve roundly. V4 keeps the full body and
the E5 -> A5 rising question (400 ms), but rounds the timbre (sine-dominant,
harmonics down to 0.07/0.025), removes saturation, uses a steeper 4.6 kHz
lowpass, stretches the release 1.5x and ends on a 58 ms smoothstep fade.

  python scripts/sounds_v4/gen_question_asked.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v4 import SoundSpec, build_row_v4, run_cli  # noqa: E402

SOUND_ID = "question_asked"
INVENTORY_ID = "P-02Q"
CLASS = "notification"
TARGET_MS = 400
EVENTS = [
    ("E3", 0, 300, 0.18, "SINE", "NOTIF_SOFT"),
    ("E4", 0, 330, 0.28, "SINE", "NOTIF_SOFT"),
    ("E5", 0, 220, 0.72, "MARIMBA", "NOTIF"),
    ("A5", 150, 230, 0.66, "TRIANGLE", "NOTIF_SOFT"),
    ("A4", 150, 220, 0.16, "TRIANGLE", "NOTIF_SOFT"),
]
FX = {
    "lowpass_hz": 4600.0,
    "reverb_ms": 140.0,
    "reverb_wet": 0.10,
    "peaking": [[950.0, -2.0, 1.0]],
    "attack_scale": 1.25,
    "release_scale": 1.5,
    "harmonics": [0.07, 0.025],
    "rms_offset_db": -0.8,
    "fade_out_ms": 58.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v4(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
