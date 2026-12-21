# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: message_send (O-03, operation).

V1 -> V2: a single soft E5 touch with an E4 sub-octave body (physicality),
sinusoidal core, quick decay and a very short room tail.

  python scripts/sounds_v2/gen_message_send.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "message_send"
INVENTORY_ID = "O-03"
CLASS = "operation"
TARGET_MS = 130
EVENTS = [
    ("E4", 0, 35, 0.18, "SINE", "OP_BODY"),
    ("E5", 0, 95, 0.90, "SINE", "OP_SHORT"),
]
FX = {"lowpass_hz": 7600.0, "reverb_ms": 65.0, "reverb_wet": 0.08}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
