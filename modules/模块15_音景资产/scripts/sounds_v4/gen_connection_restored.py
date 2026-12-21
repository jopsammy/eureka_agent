# -*- coding: utf-8 -*-
"""Per-sound f35 V4 candidate generator: connection_restored (P-05b, notification).

V4 action: **front rounding**. V3 already cured the dragged tail, but the front
of the A3 -> E4 -> A4 rise was still too electric. V4 keeps the rising gesture
and 420 ms, moves to sine-dominant additive tones, removes saturation, uses a
steeper 4th-order 4.8 kHz lowpass, slows the attack 1.6x and dries the room
further (60 ms / 6%).

  python scripts/sounds_v4/gen_connection_restored.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v4 import SoundSpec, build_row_v4, run_cli  # noqa: E402

SOUND_ID = "connection_restored"
INVENTORY_ID = "P-05"
CLASS = "notification"
TARGET_MS = 420
EVENTS = [
    ("A3", 0, 130, 0.70, "TRIANGLE", "NOTIF"),
    ("E4", 105, 130, 0.74, "TRIANGLE", "NOTIF"),
    ("A4", 210, 150, 0.80, "MARIMBA", "NOTIF_SOFT"),
]
FX = {
    "lowpass_hz": 4800.0,
    "reverb_ms": 60.0,
    "reverb_wet": 0.06,
    "attack_scale": 1.6,
    "release_scale": 1.15,
    "harmonics": [0.08, 0.03],
    "fade_out_ms": 42.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v4(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
