# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: connection_lost (P-05a, notification).

Feedback: too electric + nasal. V3 removes FM (already), drops the lowpass to
4.8kHz, adds a -3.5dB / Q1 cut at 950Hz (de-nasal), smooths the E4 -> A3 -> E3
descent with slower attacks, and dries the reverb (150ms / 14%). "Connection
slipped", not an alarm.

  python scripts/sounds_v3/gen_connection_lost.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "connection_lost"
INVENTORY_ID = "P-05"
CLASS = "notification"
TARGET_MS = 450
EVENTS = [
    ("E3", 0, 430, 0.26, "SINE", "NOTIF_SOFT"),
    ("E4", 0, 150, 0.72, "TRIANGLE", "NOTIF"),
    ("A3", 120, 150, 0.68, "TRIANGLE", "NOTIF"),
    ("E3", 235, 190, 0.66, "MARIMBA", "NOTIF_SOFT"),
]
FX = {
    "lowpass_hz": 4800.0,
    "reverb_ms": 150.0,
    "reverb_wet": 0.14,
    "sat_drive": 1.10,
    "peaking": [[950.0, -3.5, 1.0]],
    "fade_out_ms": 44.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
