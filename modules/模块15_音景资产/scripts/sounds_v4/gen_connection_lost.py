# -*- coding: utf-8 -*-
"""Per-sound f35 V4 candidate generator: connection_lost (P-05a, notification).

V4 action: **front rounding**. V3 de-nasaled it, but the onset/front of the
E4 -> A3 -> E3 descent still read as electric. V4 keeps the pitch, gesture and
450 ms, moves to sine-dominant additive tones, removes saturation, uses a steeper
4th-order 4.6 kHz lowpass, slows the attack 1.6x (soft onset) and ends on a
50 ms smoothstep fade.

  python scripts/sounds_v4/gen_connection_lost.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v4 import SoundSpec, build_row_v4, run_cli  # noqa: E402

SOUND_ID = "connection_lost"
INVENTORY_ID = "P-05"
CLASS = "notification"
TARGET_MS = 450
EVENTS = [
    ("E3", 0, 430, 0.26, "SINE", "NOTIF_SOFT"),
    ("E4", 0, 150, 0.72, "TRIANGLE", "NOTIF"),
    ("A3", 120, 150, 0.68, "TRIANGLE", "NOTIF"),
    ("E3", 235, 190, 0.66, "MARIMBA", "NOTIF_SOFT"),
]
FX = {
    "lowpass_hz": 4600.0,
    "reverb_ms": 110.0,
    "reverb_wet": 0.085,
    "peaking": [[950.0, -3.0, 1.0]],
    "attack_scale": 1.6,
    "release_scale": 1.3,
    "harmonics": [0.07, 0.025],
    "fade_out_ms": 50.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v4(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
