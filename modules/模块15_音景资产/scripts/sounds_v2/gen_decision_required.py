# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: decision_required (P-02, notification).

**Redesigned (V1 was A5-E6 FM BELL -> sharp metallic ringing).**
V2 root cause fix: remove FM/high bells entirely. A warm marimba E5 -> A4
*descending* two-note statement over a SINE pad, with an E4 settle. Same
timbre family / root as ``question_asked`` but lower, longer and "declarative",
not a question.

  python scripts/sounds_v2/gen_decision_required.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "decision_required"
INVENTORY_ID = "P-02"
CLASS = "notification"
TARGET_MS = 560
EVENTS = [
    ("E4", 0, 500, 0.30, "SINE", "NOTIF_SOFT"),
    ("E5", 0, 200, 0.85, "MARIMBA", "NOTIF"),
    ("A4", 175, 260, 0.85, "MARIMBA", "NOTIF_SOFT"),
    ("E4", 380, 160, 0.45, "TRIANGLE", "NOTIF_SOFT"),
]
FX = {
    "lowpass_hz": 5800.0,
    "reverb_ms": 240.0,
    "reverb_wet": 0.22,
    "sat_drive": 1.30,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
