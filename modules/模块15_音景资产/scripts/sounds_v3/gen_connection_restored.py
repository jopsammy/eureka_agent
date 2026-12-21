# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: connection_restored (P-05b, notification).

Feedback: good, but the tail dragged; it needs a "dry, reconnected" ending. V3
keeps the A3 -> E4 -> A4 rise but tightens to 420ms, cuts reverb to 80ms / 9%
and uses a short clean final A4, so it resolves upward with **no lingering
tail**.

  python scripts/sounds_v3/gen_connection_restored.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "connection_restored"
INVENTORY_ID = "P-05"
CLASS = "notification"
TARGET_MS = 420
EVENTS = [
    ("A3", 0, 130, 0.70, "TRIANGLE", "NOTIF"),
    ("E4", 105, 130, 0.74, "TRIANGLE", "NOTIF"),
    ("A4", 210, 150, 0.80, "MARIMBA", "NOTIF_SOFT"),
]
FX = {
    "lowpass_hz": 5200.0,
    "reverb_ms": 80.0,
    "reverb_wet": 0.09,
    "sat_drive": 1.05,
    "fade_out_ms": 30.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
