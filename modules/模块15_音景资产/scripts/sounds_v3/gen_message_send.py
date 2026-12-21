# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: message_send (O-03, operation).

Feedback: V2 still had a slight electric/spiky/stiff edge. V3 fixes it with a
10ms raised-cosine attack, a 5.6kHz lowpass (de-spike), tanh body, a short warm
reverb, and a triangle mid-body under the SINE core. Still short (120ms).

  python scripts/sounds_v3/gen_message_send.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "message_send"
INVENTORY_ID = "O-03"
CLASS = "operation"
TARGET_MS = 120
EVENTS = [
    ("E3", 0, 45, 0.14, "SINE", "OP_BODY"),
    ("E4", 0, 55, 0.22, "TRIANGLE", "OP_BODY"),
    ("E5", 0, 100, 0.85, "SINE", "OP_SHORT"),
]
FX = {
    "lowpass_hz": 5600.0,
    "reverb_ms": 55.0,
    "reverb_wet": 0.10,
    "sat_drive": 1.05,
    "fade_out_ms": 26.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
