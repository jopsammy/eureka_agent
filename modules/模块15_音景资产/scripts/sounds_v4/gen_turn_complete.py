# -*- coding: utf-8 -*-
"""Per-sound f35 V4 candidate generator: turn_complete (P-01, notification).

V4 action: **whole-file rounding**. V3 fixed the dissonant B5 tail but the whole
cue still carried an electric grain. V4 keeps the consonant E4/E5/A5/A4 chord,
the 440 ms length and the gesture, but moves to a sine-dominant additive timbre
with only a very small 2nd harmonic, removes saturation, applies a steeper
4th-order 4.4 kHz lowpass, stretches attack/release and ends on a 50 ms
smoothstep fade.

  python scripts/sounds_v4/gen_turn_complete.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v4 import SoundSpec, build_row_v4, run_cli  # noqa: E402

SOUND_ID = "turn_complete"
INVENTORY_ID = "P-01"
CLASS = "notification"
TARGET_MS = 440
EVENTS = [
    ("E4", 0, 420, 0.28, "SINE", "NOTIF_SOFT"),
    ("E5", 0, 150, 0.78, "MARIMBA", "NOTIF"),
    ("A5", 120, 210, 0.82, "MARIMBA", "NOTIF"),
    ("A4", 140, 240, 0.16, "TRIANGLE", "NOTIF_SOFT"),
]
FX = {
    "lowpass_hz": 4400.0,
    "reverb_ms": 120.0,
    "reverb_wet": 0.075,
    "attack_scale": 1.4,
    "release_scale": 1.4,
    "harmonics": [0.06, 0.02],
    "fade_out_ms": 50.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v4(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
