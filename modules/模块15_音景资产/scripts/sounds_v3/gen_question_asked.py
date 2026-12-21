# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: question_asked (P-02Q, notification).

Feedback (key): needs to be natural / rounded / full. V3 keeps the family
relationship with decision_required (E5 root, marimba + pad) but:
  * slower 12ms raised-cosine attack (no edge);
  * adds an E3 sub body + E4 pad + a soft A4 octave under the arriving A5;
  * warm 5.0kHz lowpass and a mild 950Hz peaking cut (de-nasal);
  * moderate 200ms reverb, and the "question" still rises E5 -> A5 (perfect
    fourth, consonant) and lands softly.

  python scripts/sounds_v3/gen_question_asked.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "question_asked"
INVENTORY_ID = "P-02Q"
CLASS = "notification"
TARGET_MS = 400
EVENTS = [
    ("E3", 0, 300, 0.18, "SINE", "NOTIF_SOFT"),
    ("E4", 0, 330, 0.28, "SINE", "NOTIF_SOFT"),
    ("E5", 0, 220, 0.72, "MARIMBA", "NOTIF"),
    ("A5", 150, 230, 0.66, "TRIANGLE", "NOTIF_SOFT"),
    ("A4", 150, 220, 0.16, "TRIANGLE", "NOTIF_SOFT"),
]
FX = {
    "lowpass_hz": 5000.0,
    "reverb_ms": 200.0,
    "reverb_wet": 0.18,
    "sat_drive": 1.10,
    "peaking": [[950.0, -2.5, 1.0]],
    "rms_offset_db": -0.8,
    "fade_out_ms": 46.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
