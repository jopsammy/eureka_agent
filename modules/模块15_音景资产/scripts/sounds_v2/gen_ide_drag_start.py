# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: ide_drag_start (O-05, operation).

V1 -> V2: the lightest touch in the set. A short E5 sine with an E4 body; no
edge, just enough to confirm "grab started" without a click.

  python scripts/sounds_v2/gen_ide_drag_start.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "ide_drag_start"
INVENTORY_ID = "O-05"
CLASS = "operation"
TARGET_MS = 100
EVENTS = [
    ("E4", 0, 30, 0.16, "SINE", "OP_BODY"),
    ("E5", 0, 75, 0.80, "SINE", "OP_SHORT"),
]
FX = {"lowpass_hz": 7400.0, "reverb_ms": 60.0, "reverb_wet": 0.07}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
