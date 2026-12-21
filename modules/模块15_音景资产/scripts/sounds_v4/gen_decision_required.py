# -*- coding: utf-8 -*-
"""Per-sound f35 V4 candidate generator: decision_required (P-02, notification).

V4 action: **tail rounding** (duration unchanged 560 ms). V3 fixed the clipped
ending, but the tail still had a prominent electric grain and felt a little
stiff. V4 keeps the exact E5 -> A4 -> E4 statement and length, but rounds the
timbre (sine-dominant, small harmonics), stretches the release 1.6x and ends on
a long 70 ms smoothstep fade so the tail dissolves instead of buzzing.

  python scripts/sounds_v4/gen_decision_required.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v4 import SoundSpec, build_row_v4, run_cli  # noqa: E402

SOUND_ID = "decision_required"
INVENTORY_ID = "P-02"
CLASS = "notification"
TARGET_MS = 560
EVENTS = [
    ("E3", 0, 520, 0.16, "SINE", "NOTIF_SOFT"),
    ("E4", 0, 500, 0.26, "SINE", "NOTIF_SOFT"),
    ("E5", 0, 190, 0.82, "MARIMBA", "NOTIF"),
    ("A4", 165, 240, 0.82, "MARIMBA", "NOTIF"),
    ("E4", 330, 220, 0.42, "TRIANGLE", "NOTIF_SOFT"),
]
FX = {
    "lowpass_hz": 4600.0,
    "reverb_ms": 110.0,
    "reverb_wet": 0.075,
    "peaking": [[900.0, -2.0, 1.0]],
    "attack_scale": 1.15,
    "release_scale": 1.6,
    "harmonics": [0.08, 0.03],
    "fade_out_ms": 70.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v4(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
