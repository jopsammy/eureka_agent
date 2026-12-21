# -*- coding: utf-8 -*-
"""Per-sound f35 V4 candidate generator: tool_permission_granted (O-08, operation).

V4 action: **mid de-buzz** (fine pass). The warm single E5 "yes" keeps its
pitch/length (150 ms); the marimba body becomes a sine-dominant additive tone
(2nd harmonic only, no buzz partials), saturation is removed, the lowpass is a
steeper 4th-order at 6.2 kHz and the reverb is drier.

  python scripts/sounds_v4/gen_tool_permission_granted.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v4 import SoundSpec, build_row_v4, run_cli  # noqa: E402

SOUND_ID = "tool_permission_granted"
INVENTORY_ID = "O-08"
CLASS = "operation"
TARGET_MS = 150
EVENTS = [
    ("E4", 0, 40, 0.16, "SINE", "OP_BODY"),
    ("E5", 0, 120, 0.90, "MARIMBA", "OP"),
]
FX = {
    "lowpass_hz": 6200.0,
    "reverb_ms": 50.0,
    "reverb_wet": 0.055,
    "attack_scale": 1.1,
    "release_scale": 1.2,
    "fade_out_ms": 34.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v4(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
