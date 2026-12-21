# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: tool_permission_denied (O-08b, operation).

V1 -> V2: E5-C5 descending "not this one" stays operation-level (lighter than
the error class), but with a body note and rounded triangles it reads as a
polite decline instead of a clipped beep.

  python scripts/sounds_v2/gen_tool_permission_denied.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "tool_permission_denied"
INVENTORY_ID = "O-08"
CLASS = "operation"
TARGET_MS = 170
EVENTS = [
    ("E4", 0, 35, 0.15, "SINE", "OP_BODY"),
    ("E5", 0, 75, 0.80, "TRIANGLE", "OP"),
    ("C5", 62, 95, 0.70, "TRIANGLE", "OP"),
]
FX = {"lowpass_hz": 7400.0, "reverb_ms": 70.0, "reverb_wet": 0.09}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
