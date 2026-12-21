# -*- coding: utf-8 -*-
"""Reproduction verifier for the f35 soundscape assets.

Two independent checks, both against a reference manifest:

 1. FULL  — run ``scripts/gen_soundscape.py --out <tmp>`` and compare all 20
            WAV SHA-256 values (plus the regenerated manifest) with the ref.
 2. INDEP — run each ``scripts/sounds/gen_<sound_id>.py --out <tmp>`` in its
            own subprocess and compare that WAV SHA-256 with its manifest row.

Every check shells out to a fresh Python process, so this proves both the
assembly driver and the per-sound scripts are individually reproducible.

Usage:
  python modules/模块15_音景资产/scripts/verify_repro.py
  python modules/模块15_音景资产/scripts/verify_repro.py --manifest <path>

Exit code 0 == PASS, 1 == FAIL.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
MODULE_DIR = os.path.dirname(SCRIPTS_DIR)
DRIVER = os.path.join(SCRIPTS_DIR, "gen_soundscape.py")
SOUNDS_DIR = os.path.join(SCRIPTS_DIR, "sounds")
DEFAULT_MANIFEST = os.path.join(MODULE_DIR, "manifest.json")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def _run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default=DEFAULT_MANIFEST)
    parser.add_argument("--python", default=sys.executable)
    args = parser.parse_args()

    with open(args.manifest, "r", encoding="utf-8") as f:
        ref = json.load(f)
    rows = ref["sounds"]
    total = len(rows)
    failures: list[str] = []

    print("reference manifest: %s (count=%d)" % (args.manifest, total))

    with tempfile.TemporaryDirectory(prefix="f35_verify_full_") as full_dir:
        _run([args.python, DRIVER, "--out", full_dir])

        full_ok = 0
        for row in rows:
            path = os.path.join(full_dir, row["asset"])
            actual = sha256_file(path) if os.path.exists(path) else "<missing>"
            if actual == row["sha256"]:
                full_ok += 1
                print("[FULL]  PASS %-24s %s" % (row["id"], actual))
            else:
                msg = "[FULL]  FAIL %-24s expected=%s actual=%s" % (
                    row["id"], row["sha256"], actual
                )
                print(msg)
                failures.append(msg)

        gen_manifest_path = os.path.join(full_dir, "manifest.json")
        if os.path.exists(gen_manifest_path):
            with open(gen_manifest_path, "r", encoding="utf-8") as f:
                gen_manifest = json.load(f)
            if gen_manifest == ref:
                print("[FULL]  PASS manifest identical")
            else:
                msg = "[FULL]  FAIL manifest drifted from reference"
                print(msg)
                failures.append(msg)
        else:
            msg = "[FULL]  FAIL manifest.json missing from full rebuild"
            print(msg)
            failures.append(msg)

        print("[FULL]  SUMMARY %d/%d SHA match" % (full_ok, total))

    with tempfile.TemporaryDirectory(prefix="f35_verify_indep_") as indep_root:
        indep_ok = 0
        for row in rows:
            script = os.path.join(SOUNDS_DIR, "gen_%s.py" % row["id"])
            out_dir = os.path.join(indep_root, row["id"])
            if not os.path.exists(script):
                msg = "[INDEP] FAIL %-24s missing script %s" % (row["id"], script)
                print(msg)
                failures.append(msg)
                continue
            _run([args.python, script, "--out", out_dir])
            path = os.path.join(out_dir, row["asset"])
            actual = sha256_file(path) if os.path.exists(path) else "<missing>"
            if actual == row["sha256"]:
                indep_ok += 1
                print("[INDEP] PASS %-24s %s" % (row["id"], actual))
            else:
                msg = "[INDEP] FAIL %-24s expected=%s actual=%s" % (
                    row["id"], row["sha256"], actual
                )
                print(msg)
                failures.append(msg)

        print("[INDEP] SUMMARY %d/%d SHA match" % (indep_ok, total))

    if failures:
        print("VERDICT: FAIL (%d issue(s))" % len(failures))
        return 1
    print("VERDICT: PASS (%d/%d full + %d/%d independent)" % (total, total, total, total))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
