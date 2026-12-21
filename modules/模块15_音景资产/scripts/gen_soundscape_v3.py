# -*- coding: utf-8 -*-
"""f35 **V3 candidate** soundscape generator — assembly driver.

Build-time only. Renders 22 short mono 44.1kHz PCM16 WAV assets by calling one
module per sound (``scripts/sounds_v3/gen_<sound_id>.py``), then writes
``manifest_v3.json`` and ``THIRD_PARTY_NOTICES.md`` into the output directory.

V3 = candidate only. It does **not** touch V1 (``assets/audio/f35_*.wav`` /
``assets/audio/manifest.json``) or V2 (``assets/audio/v2/``), and nothing in the
product is wired to it yet: the runtime ``catalog.ts`` still points at V1.

Usage (PYTHONPATH must point at a --no-deps pytheory install):
  python modules/模块15_音景资产/scripts/gen_soundscape_v3.py \
    --out modules/模块15_音景资产/assets/audio/v3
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

from soundscape_core_v3 import (  # noqa: E402
    GENERATOR_VERSION,
    PYTHEORY_VERSION,
    SR,
)

from sounds_v3 import (  # noqa: E402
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

# Manifest order: same as V2 (V1 inventory order, question next to its family,
# root_pacing last) so V1/V2/V3 rows line up for the three-way comparison.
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

NOTICES_TEMPLATE = (
    "# THIRD-PARTY NOTICES (f35 V3 candidate audio assets)\n\n"
    "The V3 candidate WAV assets in this directory were generated at build time by\n"
    "pytheory %s (MIT License, Copyright (c) 2026 Kenneth Reitz) using project-owned\n"
    "synthesis parameters. No third-party audio samples are included. pytheory source\n"
    "code and its runtime dependencies are NOT shipped with the product.\n\n"
    "V3 is a design candidate: it is not wired to the runtime; the runtime catalog\n"
    "still consumes the V1 assets in the parent directory. V3 only uses SINE /\n"
    "TRIANGLE / MARIMBA timbres (FM is deliberately excluded).\n" % PYTHEORY_VERSION
)


def generate(out_dir: str) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    rows = [module.generate(out_dir) for module in SOUND_MODULES]
    manifest = {
        "schema": "f35-soundscape-manifest-v3/3",
        "status": "candidate",
        "runtimeWired": False,
        "generator": GENERATOR_VERSION,
        "pytheory": PYTHEORY_VERSION,
        "sampleRate": SR,
        "channels": 1,
        "bitsPerSample": 16,
        "count": len(rows),
        "semanticCount": 19,
        "timbreSet": ["SINE", "TRIANGLE", "MARIMBA"],
        "fmFree": True,
        "classes": {
            "operation": sum(1 for r in rows if r["class"] == "operation"),
            "notification": sum(1 for r in rows if r["class"] == "notification"),
            "error": sum(1 for r in rows if r["class"] == "error"),
        },
        "sounds": rows,
    }
    manifest_path = os.path.join(out_dir, "manifest_v3.json")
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
