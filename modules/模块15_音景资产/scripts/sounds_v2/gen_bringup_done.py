# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: bringup_done (P-07, notification).

V1 -> V2: the E4-A4-E5 startup motif is now a SINE pad + triangle + marimba
layered swell with a longer room; it feels like "the stage is ready" instead
of three separated pings.

  python scripts/sounds_v2/gen_bringup_done.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "bringup_done"
INVENTORY_ID = "P-07"
CLASS = "notification"
TARGET_MS = 600
EVENTS = [
    ("E3", 0, 560, 0.28, "SINE", "NOTIF_SOFT"),
    ("E4", 0, 190, 0.68, "SINE", "NOTIF_SOFT"),
    ("A4", 155, 190, 0.74, "TRIANGLE", "NOTIF_SOFT"),
    ("E5", 300, 250, 0.78, "MARIMBA", "NOTIF_SOFT"),
]
FX = {"lowpass_hz": 6000.0, "reverb_ms": 230.0, "reverb_wet": 0.21}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
