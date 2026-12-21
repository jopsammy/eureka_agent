# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: action_success (O-09, operation).

V1 -> V2: V1's lone E6 bell was the brightest operation sound. V2 drops it a
whole octave to a warm E5-A5 marimba pair with an E4 body: still a "done"
gesture, no electric sparkle.

  python scripts/sounds_v2/gen_action_success.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "action_success"
INVENTORY_ID = "O-09"
CLASS = "operation"
TARGET_MS = 180
EVENTS = [
    ("E4", 0, 35, 0.14, "SINE", "OP_BODY"),
    ("E5", 0, 85, 0.80, "MARIMBA", "OP"),
    ("A5", 68, 100, 0.72, "MARIMBA", "OP"),
]
FX = {"lowpass_hz": 7400.0, "reverb_ms": 75.0, "reverb_wet": 0.09}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
