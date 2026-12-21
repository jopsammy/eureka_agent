# -*- coding: utf-8 -*-
"""Per-sound f35 V4 candidate generator: awaiting_elsewhere (P-08, notification).

V4 action: **front rounding**. V3 already softened the head, but the E4 -> A4
call's onset still read as electric. V4 keeps the gentle call and 400 ms, moves
to sine-dominant additive tones, removes saturation, uses a steeper 4th-order
4.6 kHz lowpass, slows the attack 1.6x, keeps the 950 Hz -2 dB de-nasal cut and
ends on a 56 ms smoothstep fade.

  python scripts/sounds_v4/gen_awaiting_elsewhere.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v4 import SoundSpec, build_row_v4, run_cli  # noqa: E402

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
    "lowpass_hz": 4600.0,
    "reverb_ms": 150.0,
    "reverb_wet": 0.11,
    "peaking": [[950.0, -2.0, 1.0]],
    "attack_scale": 1.6,
    "release_scale": 1.3,
    "harmonics": [0.07, 0.025],
    "rms_offset_db": -1.0,
    "fade_out_ms": 56.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v4(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
