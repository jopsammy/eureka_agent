# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: tool_permission_denied (O-08b, operation).

V2 -> V3: intent kept (E5 -> C5 descending "not this one", a polite decline).
V3 softens the triangles, tightens to 165ms and dries the room.

  python scripts/sounds_v3/gen_tool_permission_denied.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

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
    "lowpass_hz": 6500.0,
    "reverb_ms": 55.0,
    "reverb_wet": 0.08,
    "sat_drive": 1.05,
    "fade_out_ms": 26.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
