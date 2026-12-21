# -*- coding: utf-8 -*-
"""f35 soundscape asset generator (W4-P4 / D1) — assembly driver.

Build-time only. Renders the 20 short mono 44.1kHz PCM16 WAV assets by calling
one module per sound (``scripts/sounds/gen_<sound_id>.py``), then writes
``manifest.json`` and ``THIRD_PARTY_NOTICES.md`` into the output directory.

The shared audio pipeline and class-level targets live in
``scripts/soundscape_core.py``; each sound's parameters live only in its own
module, so a single asset can be reproduced independently:

  python scripts/sounds/gen_<sound_id>.py --out <dir>

Usage (PYTHONPATH must point at a --no-deps pytheory install):
  python modules/模块15_音景资产/scripts/gen_soundscape.py --out modules/模块15_音景资产/assets/audio

Runtime note: cherry consumes these WAV via static Vite `?url` imports from
`cherry-studio-v1.9/src/renderer/src/services/soundscape/catalog.ts`
(rendered at build time; zero runtime fetch). This module is the canonical source.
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

from soundscape_core import (  # noqa: E402
    GENERATOR_VERSION,
    OVERLAP_MS,
    PYTHEORY_VERSION,
    SR,
)

from sounds import (  # noqa: E402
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
    gen_subagent_terminal,
    gen_tool_failed,
    gen_tool_permission_denied,
    gen_tool_permission_granted,
    gen_tool_rejected,
    gen_turn_complete,
    gen_turn_failed,
)

# Manifest order = inventory order (O-01..O-09, P-01..P-08).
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
    gen_tool_rejected,
    gen_tool_failed,
    gen_turn_failed,
    gen_connection_lost,
    gen_connection_restored,
    gen_subagent_terminal,
    gen_bringup_done,
    gen_awaiting_elsewhere,
]

NOTICES_TEMPLATE = (
    "# THIRD-PARTY NOTICES (f35 audio assets)\n\n"
    "The WAV assets in this directory were generated at build time by\n"
    "pytheory %s (MIT License, Copyright (c) 2026 Kenneth Reitz) using\n"
    "project-owned synthesis parameters. No third-party audio samples are\n"
    "included. pytheory source code and its runtime dependencies are NOT\n"
    "shipped with the product.\n" % PYTHEORY_VERSION
)


def generate(out_dir: str) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    rows = [module.generate(out_dir) for module in SOUND_MODULES]
    manifest = {
        "schema": "f35-soundscape-manifest/1",
        "generator": GENERATOR_VERSION,
        "pytheory": PYTHEORY_VERSION,
        "sampleRate": SR,
        "channels": 1,
        "bitsPerSample": 16,
        "overlapMs": OVERLAP_MS,
        "count": len(rows),
        "sounds": rows,
    }
    manifest_path = os.path.join(out_dir, "manifest.json")
    with io.open(manifest_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")
    with io.open(os.path.join(out_dir, "THIRD_PARTY_NOTICES.md"), "w", encoding="utf-8", newline="\n") as f:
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
