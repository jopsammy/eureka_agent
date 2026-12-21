# -*- coding: utf-8 -*-
"""Per-sound f35 V4 candidate generator: turn_failed (P-04, error).

V4 action: **whole-file rounding**. V3 de-nasaled it but the whole descending
E3 -> A2 -> E2 cue still carried an electric grain. V4 keeps the descent and
550 ms but moves to sine-dominant additive tones with only 0.05/0.02 harmonics,
removes saturation, uses a steeper 4th-order 3.5 kHz lowpass, stretches
attack/release and ends on a 55 ms smoothstep fade.

  python scripts/sounds_v4/gen_turn_failed.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v4 import SoundSpec, build_row_v4, run_cli  # noqa: E402

SOUND_ID = "turn_failed"
INVENTORY_ID = "P-04"
CLASS = "error"
TARGET_MS = 550
EVENTS = [
    ("E2", 0, 90, 0.20, "SINE", "ERROR_LOW"),
    ("E3", 0, 230, 0.82, "TRIANGLE", "ERROR"),
    ("A2", 180, 230, 0.72, "MARIMBA", "ERROR_LOW"),
    ("E2", 340, 190, 0.55, "TRIANGLE", "ERROR_LOW"),
]
FX = {
    "lowpass_hz": 3500.0,
    "reverb_ms": 70.0,
    "reverb_wet": 0.05,
    "peaking": [[950.0, -3.5, 1.0]],
    "attack_scale": 1.4,
    "release_scale": 1.3,
    "harmonics": [0.05, 0.02],
    "fade_out_ms": 55.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v4(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
