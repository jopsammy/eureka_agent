# -*- coding: utf-8 -*-
"""Per-sound f35 V4 candidate generator: tool_rejected (P-03a, error).

V4 action: **front / mid rounding**. V3 fixed the nasal tone but the first
half still read as electric. V4 keeps the low E3 -> A2 resolution and 450 ms,
but moves to sine-dominant additive tones (tiny 2nd/3rd only), removes
saturation, steepens the lowpass to 4th-order at 3.7 kHz, slows the attack 1.3x
and keeps the -3.5 dB / Q1 950 Hz de-nasal cut.

  python scripts/sounds_v4/gen_tool_rejected.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v4 import SoundSpec, build_row_v4, run_cli  # noqa: E402

SOUND_ID = "tool_rejected"
INVENTORY_ID = "P-03"
CLASS = "error"
TARGET_MS = 450
EVENTS = [
    ("E2", 0, 80, 0.20, "SINE", "ERROR_LOW"),
    ("E3", 0, 230, 0.82, "TRIANGLE", "ERROR"),
    ("A2", 172, 270, 0.78, "MARIMBA", "ERROR_LOW"),
]
FX = {
    "lowpass_hz": 3700.0,
    "reverb_ms": 80.0,
    "reverb_wet": 0.055,
    "peaking": [[950.0, -3.5, 1.0]],
    "attack_scale": 1.3,
    "release_scale": 1.2,
    "harmonics": [0.07, 0.025],
    "fade_out_ms": 50.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v4(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
