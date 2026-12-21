# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: tool_failed (P-03b, error).

Feedback: direction right, but nasal. V3 keeps the E3 + soft D3 downward tail
(the deliberate "wrong" interval) but de-nasals it with a -4dB / Q1 peaking cut
at 950Hz, a 4.0kHz lowpass, and a stronger E2 low body. Shorter (330ms).

  python scripts/sounds_v3/gen_tool_failed.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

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
    "lowpass_hz": 4000.0,
    "reverb_ms": 130.0,
    "reverb_wet": 0.13,
    "sat_drive": 1.45,
    "peaking": [[950.0, -4.0, 1.0]],
    "fade_out_ms": 46.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
