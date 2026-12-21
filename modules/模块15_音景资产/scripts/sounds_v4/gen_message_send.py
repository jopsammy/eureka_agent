# -*- coding: utf-8 -*-
"""Per-sound f35 V4 candidate generator: message_send (O-03, operation).

V4 action: **tail de-buzz**. V3 was rounder than V2 but the tail still had an
electric grain. The pitch/interval/semantic/duration (120 ms) are unchanged;
the timbre is now sine-dominant (no tanh, no upper partials), the lowpass is a
steeper 4th-order at 5.8 kHz, the release is stretched 1.4x and the file ends on
a 40 ms smoothstep fade so the tail decays smoothly instead of buzzing out.

  python scripts/sounds_v4/gen_message_send.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v4 import SoundSpec, build_row_v4, run_cli  # noqa: E402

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
    "lowpass_hz": 5800.0,
    "reverb_ms": 35.0,
    "reverb_wet": 0.035,
    "attack_scale": 1.15,
    "release_scale": 1.4,
    "fade_out_ms": 40.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v4(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
