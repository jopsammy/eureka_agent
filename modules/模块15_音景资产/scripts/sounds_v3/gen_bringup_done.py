# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: bringup_done (P-07, notification).

Feedback: the tail felt stiff; a startup-complete cue should say "certain /
ready". V3 turns the rise into a stable **terminal cadence**: E4 -> A4 -> E5
(landing an octave above E4), then a soft B4 perfect-fifth underneath the final
E5 so the ending is a stable E power chord (E4/B4/E5). Long smooth release, and
shorter (500ms) so it settles rather than drags.

  python scripts/sounds_v3/gen_bringup_done.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "bringup_done"
INVENTORY_ID = "P-07"
CLASS = "notification"
TARGET_MS = 500
EVENTS = [
    ("E3", 0, 440, 0.24, "SINE", "NOTIF_SOFT"),
    ("E4", 0, 190, 0.62, "SINE", "NOTIF_SOFT"),
    ("A4", 150, 190, 0.70, "TRIANGLE", "NOTIF_SOFT"),
    ("E5", 290, 190, 0.78, "MARIMBA", "NOTIF"),
    ("B4", 300, 170, 0.28, "TRIANGLE", "NOTIF_SOFT"),
]
FX = {
    "lowpass_hz": 5200.0,
    "reverb_ms": 160.0,
    "reverb_wet": 0.15,
    "sat_drive": 1.10,
    "fade_out_ms": 28.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
