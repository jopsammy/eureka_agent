# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: tool_rejected (P-03a, error).

V1 -> V2: V1 used FM low bells (A3-E3) with a hard attack. V2 keeps the low
register but moves to triangle + marimba, adds an E2 body, tanh saturation for
weight and a 4.5kHz lowpass: presence comes from low-mid mass, not from harsh
highs. The descent A-side resolves downward.

  python scripts/sounds_v2/gen_tool_rejected.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "tool_rejected"
INVENTORY_ID = "P-03"
CLASS = "error"
TARGET_MS = 470
EVENTS = [
    ("E2", 0, 70, 0.15, "SINE", "ERROR_LOW"),
    ("E3", 0, 200, 0.82, "TRIANGLE", "ERROR"),
    ("A2", 172, 260, 0.78, "MARIMBA", "ERROR_LOW"),
]
FX = {
    "highpass_hz": 45.0,
    "lowpass_hz": 4500.0,
    "reverb_ms": 160.0,
    "reverb_wet": 0.16,
    "sat_drive": 1.65,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
