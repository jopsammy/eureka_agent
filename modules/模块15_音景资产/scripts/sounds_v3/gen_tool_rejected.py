# -*- coding: utf-8 -*-
"""Per-sound f35 V3 candidate generator: tool_rejected (P-03a, error).

Feedback: direction right, but a "blocked-nose" nasal tone. V3 keeps the low
E3 -> A2 downward resolution but:
  * stays FM-free (triangle + marimba + SINE sub);
  * applies a -4dB / Q1 peaking cut at 950Hz (700-1300Hz de-nasal band);
  * strengthens the low body (E2) and keeps a 4.0kHz lowpass, so presence comes
    from low-frequency weight rather than midrange/nasal energy.

  python scripts/sounds_v3/gen_tool_rejected.py --out <dir>
"""
from __future__ import annotations

import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v3 import SoundSpec, build_row_v3, run_cli  # noqa: E402

SOUND_ID = "tool_rejected"
INVENTORY_ID = "P-03"
CLASS = "error"
TARGET_MS = 450
EVENTS = [
    ("E2", 0, 80, 0.20, "SINE", "ERROR_LOW"),
    ("E3", 0, 230, 0.82, "TRIANGLE", "ERROR"),
    ("A2", 172, 270, 0.78, "MARIMBA", "ERROR_LOW"),
]
FX = {
    "lowpass_hz": 4000.0,
    "reverb_ms": 130.0,
    "reverb_wet": 0.13,
    "sat_drive": 1.45,
    "peaking": [[950.0, -4.0, 1.0]],
    "fade_out_ms": 48.0,
}

SPEC = SoundSpec(SOUND_ID, INVENTORY_ID, CLASS, TARGET_MS, EVENTS, FX)


def generate(out_dir: str) -> dict:
    return build_row_v3(SPEC, out_dir)


if __name__ == "__main__":
    raise SystemExit(run_cli(SPEC))
