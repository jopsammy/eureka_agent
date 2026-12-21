# -*- coding: utf-8 -*-
"""Per-sound f35 V4 candidate generator: tool_permission_denied (O-08, operation).

V4 action: **mid de-buzz** (fine pass). The polite descending E5 -> C5 keeps its
gesture and 165 ms length; the triangles become sine-dominant additive tones,
saturation is removed, the lowpass is a steeper 4th-order at 5.8 kHz and the
reverb is drier so the middle no longer fizzes.

  python scripts/sounds_v4/gen_tool_permission_denied.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v4 import SoundSpec, build_row_v4, run_cli  # noqa: E402

SOUND_ID = "tool_permission_denied"
INVENTORY_ID = "O-08"
CLASS = "operation"
TARGET_MS = 165
EVENTS = [
    ("E4", 0, 35, 0.14, "SINE", "OP_BODY"),
    ("E5", 0, 75, 0.80, "TRIANGLE", "OP"),
    ("C5", 62, 95, 0.70, "TRIANGLE", "OP"),
]
FX = {
    "lowpass_hz": 5800.0,
    "reverb_ms": 45.0,
    "reverb_wet": 0.05,
    "attack_scale": 1.15,
    "release_scale": 1.25,
    "fade_out_ms": 34.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v4(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
