# -*- coding: utf-8 -*-
"""Per-sound f35 V4 candidate generator: bringup_done (P-07, notification).

V4 action: **whole-file rounding** while keeping the "certain / ready" cadence.
V3 landed on a stable E4/B4/E5 terminal chord; V4 keeps that exact cadence and
500 ms, but moves to sine-dominant additive tones (small harmonics only),
removes saturation, uses a steeper 4th-order 4.6 kHz lowpass, stretches
attack/release and ends on a 50 ms smoothstep fade so the whole cue is rounder
yet still clearly resolving.

  python scripts/sounds_v4/gen_bringup_done.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v4 import SoundSpec, build_row_v4, run_cli  # noqa: E402

SOUND_ID = "bringup_done"
INVENTORY_ID = "P-07"
CLASS = "notification"
TARGET_MS = 500
EVENTS = [
    ("E3", 0, 440, 0.24, "SINE", "NOTIF_SOFT"),
    ("E4", 0, 190, 0.62, "SINE", "NOTIF_SOFT"),
    ("A4", 150, 190, 0.70, "TRIANGLE", "NOTIF_SOFT"),
    ("E5", 290, 190, 0.78, "MARIMBA", "NOTIF"),
    ("B4", 300, 170, 0.28, "TRIANGLE", "NOTIF_SOFT"),
]
FX = {
    "lowpass_hz": 4600.0,
    "reverb_ms": 110.0,
    "reverb_wet": 0.085,
    "attack_scale": 1.3,
    "release_scale": 1.3,
    "harmonics": [0.07, 0.025],
    "fade_out_ms": 50.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v4(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
