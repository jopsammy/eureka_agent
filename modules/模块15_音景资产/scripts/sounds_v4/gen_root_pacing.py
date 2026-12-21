# -*- coding: utf-8 -*-
"""Per-sound f35 V4 candidate generator: root_pacing (P-12, notification).

V4 action: **tail rounding** (type/duration unchanged 460 ms). V3 compressed the
600 -> 460 ms heartbeat gesture and was close, but the very last part still had
a faint electric grain. V4 keeps the exact E3 double-click -> A3 -> E4 pattern
and 460 ms, rounds the timbre (sine-dominant, small harmonics), removes
saturation, uses a steeper 4th-order 4.8 kHz lowpass, stretches the release 1.5x
and ends on a 60 ms smoothstep fade.

  python scripts/sounds_v4/gen_root_pacing.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v4 import SoundSpec, build_row_v4, run_cli  # noqa: E402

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
    "lowpass_hz": 4800.0,
    "reverb_ms": 120.0,
    "reverb_wet": 0.085,
    "attack_scale": 1.15,
    "release_scale": 1.5,
    "harmonics": [0.08, 0.03],
    "fade_out_ms": 60.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v4(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
