# -*- coding: utf-8 -*-
"""Per-sound f35 V2 candidate generator: ide_ref_dropped (O-04, operation).

V1 -> V2: A4-E5 marimba drop with an A3 body under the first note; the wood
timbre stays, the click is gone, a small tail makes the drop feel placed.

  python scripts/sounds_v2/gen_ide_ref_dropped.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v2 import SoundSpec, build_row_v2, run_cli  # noqa: E402

SOUND_ID = "ide_ref_dropped"
INVENTORY_ID = "O-04"
CLASS = "operation"
TARGET_MS = 170
EVENTS = [
    ("A3", 0, 40, 0.18, "SINE", "OP_BODY"),
    ("A4", 0, 65, 0.85, "MARIMBA", "OP"),
    ("E5", 55, 85, 0.90, "MARIMBA", "OP"),
]
FX = {"lowpass_hz": 7600.0, "reverb_ms": 70.0, "reverb_wet": 0.09}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v2(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
