# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: tool_permission_granted (O-08a, operation).

V1 -> V2: one warm E5 marimba "yes" with an E4 body; the grant is a soft,
grounded confirmation rather than a bright ping.

  python scripts/sounds_v2/gen_tool_permission_granted.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "tool_permission_granted"
INVENTORY_ID = "O-08"
CLASS = "operation"
TARGET_MS = 160
EVENTS = [
    ("E4", 0, 40, 0.16, "SINE", "OP_BODY"),
    ("E5", 0, 120, 0.90, "MARIMBA", "OP"),
]
FX = {"lowpass_hz": 7600.0, "reverb_ms": 75.0, "reverb_wet": 0.09}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
