# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: tool_failed (P-03b, error).

V1 -> V2: a single low E3 was functional but thin. V2 adds an E2 body and a
soft minor-second D3 tail (downward resolution), with tanh weight and a
4.4kHz lowpass; it says "this did not work" without a high-frequency sting.

  python scripts/sounds_v2/gen_tool_failed.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "tool_failed"
INVENTORY_ID = "P-03"
CLASS = "error"
TARGET_MS = 370
EVENTS = [
    ("E2", 0, 70, 0.15, "SINE", "ERROR_LOW"),
    ("E3", 0, 220, 0.85, "TRIANGLE", "ERROR"),
    ("D3", 176, 180, 0.50, "MARIMBA", "ERROR_LOW"),
]
FX = {
    "highpass_hz": 45.0,
    "lowpass_hz": 4400.0,
    "reverb_ms": 150.0,
    "reverb_wet": 0.15,
    "sat_drive": 1.60,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
