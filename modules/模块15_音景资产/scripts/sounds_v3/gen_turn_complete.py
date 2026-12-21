# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: turn_complete (P-01, notification).

Feedback (key): V2's tail turned dissonant. Root cause: the B5 "fifth" was a
perfect fifth above E5 but a **major second above A5** (A5-B5 rubs). V3 removes
B5 and adds **A4** instead (an octave below A5, a perfect fifth from E5), so the
whole tail E4/E5/A5/A4 is consonant (octaves + perfect fourth/fifth) and there
is no near-unison beating. The final A5 has a long smooth release.

  python scripts/sounds_v3/gen_turn_complete.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "turn_complete"
INVENTORY_ID = "P-01"
CLASS = "notification"
TARGET_MS = 440
EVENTS = [
    ("E4", 0, 420, 0.28, "SINE", "NOTIF_SOFT"),
    ("E5", 0, 150, 0.78, "MARIMBA", "NOTIF"),
    ("A5", 120, 210, 0.82, "MARIMBA", "NOTIF"),
    ("A4", 140, 240, 0.16, "TRIANGLE", "NOTIF_SOFT"),
]
FX = {
    "lowpass_hz": 5200.0,
    "reverb_ms": 170.0,
    "reverb_wet": 0.16,
    "sat_drive": 1.10,
    "fade_out_ms": 48.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
