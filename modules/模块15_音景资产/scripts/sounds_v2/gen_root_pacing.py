# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: root_pacing (P-12, notification).

**New semantic — main-thread pacing recovery.** Maps to F34 ``root_repacing``
(main thread stalls -> auto-terminate -> pacing/resume). Sound idea: two soft
low E3 "heartbeats" followed by a warm A3 -> E4 lift: "recovered, continuing",
not an alarm. Distinct from ``connection_restored`` (network, rising three-note
A3-E4-A4, no heartbeat pulse).

Sound design only in this batch — no runtime wiring.

  python scripts/sounds_v2/gen_root_pacing.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "root_pacing"
INVENTORY_ID = "P-12"
CLASS = "notification"
TARGET_MS = 600
EVENTS = [
    ("E3", 0, 120, 0.55, "SINE", "NOTIF"),
    ("E3", 140, 120, 0.50, "SINE", "NOTIF"),
    ("A3", 270, 140, 0.60, "TRIANGLE", "NOTIF"),
    ("E4", 400, 190, 0.65, "MARIMBA", "NOTIF_SOFT"),
]
FX = {"lowpass_hz": 6000.0, "reverb_ms": 210.0, "reverb_wet": 0.20, "sat_drive": 1.20}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
