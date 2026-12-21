# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: subagent_terminal (P-06, notification).

Feedback: same dissonant-tail problem as turn_complete. V2 used a B5 "fifth"
that was a major second above A5 (beating). V3 replaces it with A4 (an octave
below A5, a perfect fifth from E5), so E4/E5/A5/A4 is fully consonant; the final
A5 gets a smooth release. Shorter than turn_complete (300ms).

  python scripts/sounds_v3/gen_subagent_terminal.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "subagent_terminal"
INVENTORY_ID = "P-06"
CLASS = "notification"
TARGET_MS = 300
EVENTS = [
    ("E4", 0, 240, 0.18, "SINE", "NOTIF_SOFT"),
    ("E5", 0, 90, 0.78, "MARIMBA", "NOTIF"),
    ("A5", 72, 140, 0.80, "MARIMBA", "NOTIF"),
    ("A4", 80, 140, 0.16, "TRIANGLE", "NOTIF_SOFT"),
]
FX = {
    "lowpass_hz": 5200.0,
    "reverb_ms": 150.0,
    "reverb_wet": 0.15,
    "sat_drive": 1.08,
    "fade_out_ms": 40.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
