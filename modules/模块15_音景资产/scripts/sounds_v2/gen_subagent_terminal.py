# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: subagent_terminal (P-06, notification).

V1 -> V2: E5-A5 marimba kept, with an E4 pad and a soft B5 fifth to make the
subagent "finished" cue fuller and less plucky.

  python scripts/sounds_v2/gen_subagent_terminal.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "subagent_terminal"
INVENTORY_ID = "P-06"
CLASS = "notification"
TARGET_MS = 320
EVENTS = [
    ("E4", 0, 260, 0.20, "SINE", "NOTIF_SOFT"),
    ("E5", 0, 95, 0.80, "MARIMBA", "NOTIF"),
    ("A5", 75, 150, 0.80, "MARIMBA", "NOTIF"),
    ("B5", 80, 140, 0.30, "TRIANGLE", "NOTIF_SOFT"),
]
FX = {"lowpass_hz": 6000.0, "reverb_ms": 190.0, "reverb_wet": 0.18}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
