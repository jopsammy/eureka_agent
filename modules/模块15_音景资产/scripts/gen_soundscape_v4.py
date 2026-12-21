# -*- coding: utf-8 -*-
"""f35 **V4 candidate** soundscape generator — assembly driver.

Build-time only. Renders 22 short mono 44.1kHz PCM16 WAV assets by calling one
module per sound (``scripts/sounds_v4/gen_<sound_id>.py``), then writes
``manifest_v4.json`` and ``THIRD_PARTY_NOTICES.md`` into the output directory.

V4 = de-buzz / rounding polish on top of V3. It does **not** touch V1
(``assets/audio/f35_*.wav`` / ``manifest.json``), V2 (``assets/audio/v2/``) or
V3 (``assets/audio/v3/``), and nothing in the product is wired to it yet: the
runtime ``catalog.ts`` still points at V1.

The 8 frozen cues reuse the V3 core + V3 parameters, so their WAVs are
byte-for-byte identical to V3. The other 14 use ``soundscape_core_v4`` (sine-
dominant additive timbre, no saturation, steep 4th-order lowpass, smoothstep
envelope, smooth short IR, explicit tail fade).

Usage (PYTHONPATH must point at a --no-deps pytheory install):
  python modules/模块15_音景资产/scripts/gen_soundscape_v4.py \
    --out modules/模块15_音景资产/assets/audio/v4
"""

from __future__ import annotations

import argparse
import io
import json
import os
import sys

_SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from soundscape_core_v4 import (  # noqa: E402
    GENERATOR_VERSION,
    PYTHEORY_VERSION,
    SR,
)

from sounds_v4 import (  # noqa: E402
    gen_action_success,
    gen_awaiting_elsewhere,
    gen_bringup_done,
    gen_connection_lost,
    gen_connection_restored,
    gen_decision_required,
    gen_decision_submitted,
    gen_ide_drag_start,
    gen_ide_panel_toggle,
    gen_ide_ref_dropped,
    gen_madoka_disengage,
    gen_madoka_engage,
    gen_message_send,
    gen_question_asked,
    gen_root_pacing,
    gen_subagent_terminal,
    gen_tool_failed,
    gen_tool_permission_denied,
    gen_tool_permission_granted,
    gen_tool_rejected,
    gen_turn_complete,
    gen_turn_failed,
)

# Manifest order: same as V2/V3 (V1 inventory order, question next to its
# family, root_pacing last) so the four versions line up for comparison.
SOUND_MODULES = [
    gen_madoka_engage,
    gen_madoka_disengage,
    gen_message_send,
    gen_ide_ref_dropped,
    gen_ide_drag_start,
    gen_ide_panel_toggle,
    gen_decision_submitted,
    gen_tool_permission_granted,
    gen_tool_permission_denied,
    gen_action_success,
    gen_turn_complete,
    gen_decision_required,
    gen_question_asked,
    gen_tool_rejected,
    gen_tool_failed,
    gen_turn_failed,
    gen_connection_lost,
    gen_connection_restored,
    gen_subagent_terminal,
    gen_bringup_done,
    gen_awaiting_elsewhere,
    gen_root_pacing,
]

FROZEN_IDS = [
    "madoka_engage",
    "madoka_disengage",
    "ide_ref_dropped",
    "ide_drag_start",
    "ide_panel_toggle",
    "decision_submitted",
    "action_success",
    "subagent_terminal",
]

TUNED_IDS = [
    "message_send",
    "tool_permission_granted",
    "tool_permission_denied",
    "turn_complete",
    "decision_required",
    "question_asked",
    "tool_rejected",
    "tool_failed",
    "turn_failed",
    "connection_lost",
    "connection_restored",
    "bringup_done",
    "awaiting_elsewhere",
    "root_pacing",
]

NOTICES_TEMPLATE = (
    "# THIRD-PARTY NOTICES (f35 V4 candidate audio assets)\n\n"
    "The V4 candidate WAV assets in this directory were generated at build time by\n"
    "pytheory %s (MIT License, Copyright (c) 2026 Kenneth Reitz) for the 8 frozen\n"
    "cues, and by project-owned pure-sine additive synthesis (numpy/scipy) for the\n"
    "14 tuned cues. No third-party audio samples are included. pytheory source code\n"
    "and its runtime dependencies are NOT shipped with the product.\n\n"
    "V4 is a design candidate: it is not wired to the runtime; the runtime catalog\n"
    "still consumes the V1 assets in the parent directory. The 8 frozen cues are\n"
    "byte-for-byte identical to V3; the 14 tuned cues are saturation-free,\n"
    "sine-dominant additive tones with a steep lowpass and a smooth tail fade.\n"
    % PYTHEORY_VERSION
)


def generate(out_dir: str) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    rows = [module.generate(out_dir) for module in SOUND_MODULES]
    manifest = {
        "schema": "f35-soundscape-manifest-v4/4",
        "status": "candidate",
        "runtimeWired": False,
        "generator": GENERATOR_VERSION,
        "pytheory": PYTHEORY_VERSION,
        "sampleRate": SR,
        "channels": 1,
        "bitsPerSample": 16,
        "count": len(rows),
        "semanticCount": 19,
        "frozenCount": len(FROZEN_IDS),
        "tunedCount": len(TUNED_IDS),
        "saturationFree": True,
        "lowpassOrder": 4,
        "timbreModel": "sine-additive-loworder-harmonics (tuned) / v3-frozen (8)",
        "frozenIds": list(FROZEN_IDS),
        "tunedIds": list(TUNED_IDS),
        "classes": {
            "operation": sum(1 for r in rows if r["class"] == "operation"),
            "notification": sum(1 for r in rows if r["class"] == "notification"),
            "error": sum(1 for r in rows if r["class"] == "error"),
        },
        "sounds": rows,
    }
    manifest_path = os.path.join(out_dir, "manifest_v4.json")
    with io.open(manifest_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")
    with io.open(
        os.path.join(out_dir, "THIRD_PARTY_NOTICES.md"), "w", encoding="utf-8", newline="\n"
    ) as f:
        f.write(NOTICES_TEMPLATE)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    manifest = generate(args.out)
    print(json.dumps({"out": args.out, "count": manifest["count"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
