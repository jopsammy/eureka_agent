# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: question_asked (P-02Q, notification).

**New semantic.** Same design family as ``decision_required``: same root E5,
same marimba + SINE pad, same room. But this one is *shorter, lighter and
rising* (E5 -> A5) — "a question is being asked" rather than "a decision is
settled". Same source (``question_card``), different gesture.

  python scripts/sounds_v2/gen_question_asked.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "question_asked"
INVENTORY_ID = "P-02Q"
CLASS = "notification"
TARGET_MS = 380
EVENTS = [
    ("E4", 0, 340, 0.20, "SINE", "NOTIF_SOFT"),
    ("E5", 0, 170, 0.70, "MARIMBA", "NOTIF"),
    ("A5", 138, 170, 0.62, "TRIANGLE", "NOTIF_SOFT"),
]
FX = {
    "lowpass_hz": 6200.0,
    "reverb_ms": 200.0,
    "reverb_wet": 0.20,
    "sat_drive": 1.20,
    "rms_offset_db": -0.8,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
