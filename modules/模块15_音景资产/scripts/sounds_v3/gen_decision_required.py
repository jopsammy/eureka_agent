# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: decision_required (P-02, notification).

Feedback: the calm low register was right, but the ending was abrupt. V3 keeps
the 560ms length and the E5 -> A4 descending statement, but the final E4 settle
now starts earlier with a longer note (~220ms) and the file gets a long 60ms
cosine fade, so the tail resolves smoothly instead of being cut.

  python scripts/sounds_v3/gen_decision_required.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "decision_required"
INVENTORY_ID = "P-02"
CLASS = "notification"
TARGET_MS = 560
EVENTS = [
    ("E3", 0, 520, 0.16, "SINE", "NOTIF_SOFT"),
    ("E4", 0, 500, 0.26, "SINE", "NOTIF_SOFT"),
    ("E5", 0, 190, 0.82, "MARIMBA", "NOTIF"),
    ("A4", 165, 240, 0.82, "MARIMBA", "NOTIF"),
    ("E4", 330, 220, 0.42, "TRIANGLE", "NOTIF_SOFT"),
]
FX = {
    "lowpass_hz": 5200.0,
    "reverb_ms": 190.0,
    "reverb_wet": 0.17,
    "sat_drive": 1.20,
    "peaking": [[900.0, -2.5, 1.0]],
    "fade_out_ms": 60.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
