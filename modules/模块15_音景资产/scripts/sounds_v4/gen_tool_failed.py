# -*- coding: utf-8 -*-
"""Per-sound f35 V4 candidate generator: tool_failed (P-03b, error).

V4 action: **front / mid rounding**. V3 kept the deliberate E3 + soft D3
"wrong" tail but the front-mid still fizzes. V4 keeps the interval and 330 ms,
moves to sine-dominant additive tones, removes saturation, steepens the lowpass
to 4th-order at 3.7 kHz and slows the attack 1.3x.

  python scripts/sounds_v4/gen_tool_failed.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v4 import SoundSpec, build_row_v4, run_cli  # noqa: E402

SOUND_ID = "tool_failed"
INVENTORY_ID = "P-03"
CLASS = "error"
TARGET_MS = 330
EVENTS = [
    ("E2", 0, 85, 0.20, "SINE", "ERROR_LOW"),
    ("E3", 0, 210, 0.85, "TRIANGLE", "ERROR"),
    ("D3", 150, 165, 0.45, "MARIMBA", "ERROR_LOW"),
]
FX = {
    "lowpass_hz": 3700.0,
    "reverb_ms": 80.0,
    "reverb_wet": 0.055,
    "peaking": [[950.0, -3.5, 1.0]],
    "attack_scale": 1.3,
    "release_scale": 1.15,
    "harmonics": [0.07, 0.025],
    "fade_out_ms": 46.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v4(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
