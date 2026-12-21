# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: connection_restored (P-05b, notification).

V1 -> V2: A3-E4-A4 kept with an A3 pad and a warm marimba top; it is the
mirror of ``connection_lost`` (rising, brighter) and deliberately distinct from
``root_pacing`` (which pulses E3 twice before lifting).

  python scripts/sounds_v2/gen_connection_restored.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "connection_restored"
INVENTORY_ID = "P-05"
CLASS = "notification"
TARGET_MS = 520
EVENTS = [
    ("A3", 0, 470, 0.26, "SINE", "NOTIF_SOFT"),
    ("A3", 0, 140, 0.70, "TRIANGLE", "NOTIF"),
    ("E4", 120, 140, 0.75, "TRIANGLE", "NOTIF"),
    ("A4", 240, 200, 0.80, "MARIMBA", "NOTIF_SOFT"),
]
FX = {"lowpass_hz": 6000.0, "reverb_ms": 210.0, "reverb_wet": 0.20}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
