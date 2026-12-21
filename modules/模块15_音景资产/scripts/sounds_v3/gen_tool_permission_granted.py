# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: tool_permission_granted (O-08a, operation).

V2 -> V3: intent kept (a warm single E5 marimba "yes"). V3 trims length to
150ms and dries the room slightly so it stays a light touch.

  python scripts/sounds_v3/gen_tool_permission_granted.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "tool_permission_granted"
INVENTORY_ID = "O-08"
CLASS = "operation"
TARGET_MS = 150
EVENTS = [
    ("E4", 0, 40, 0.16, "SINE", "OP_BODY"),
    ("E5", 0, 120, 0.90, "MARIMBA", "OP"),
]
FX = {
    "lowpass_hz": 6800.0,
    "reverb_ms": 60.0,
    "reverb_wet": 0.08,
    "sat_drive": 1.05,
    "fade_out_ms": 26.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
