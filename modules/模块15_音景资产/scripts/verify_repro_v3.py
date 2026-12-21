# -*- coding: utf-8 -*-
"""Reproduction verifier for the f35 **V3 candidate** soundscape assets.

Four independent checks (each shells out to a fresh Python process):

  1. FULL  — run ``scripts/gen_soundscape_v3.py --out <tmp>`` and compare all
             22 WAV SHA-256 values (plus the regenerated manifest) with the V3
             reference manifest.
  2. INDEP — run each ``scripts/sounds_v3/gen_<sound_id>.py --out <tmp>`` in its
             own subprocess and compare that WAV SHA-256 with its manifest row.
  3. V1    — hash the 20 V1 WAVs and compare against the V1 manifest: proves the
             V3 batch did not touch the frozen V1 assets.
  4. V2    — hash the 22 V2 WAVs and compare against the V2 manifest: proves the
             V3 batch did not touch the frozen V2 assets.

Usage:
  python modules/模块15_音景资产/scripts/verify_repro_v3.py
  python modules/模块15_音景资产/scripts/verify_repro_v3.py --manifest <path>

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
DRIVER = os.path.join(SCRIPTS_DIR, "gen_soundscape_v3.py")
SOUNDS_DIR = os.path.join(SCRIPTS_DIR, "sounds_v3")
AUDIO_DIR = os.path.join(MODULE_DIR, "assets", "audio")
DEFAULT_MANIFEST = os.path.join(AUDIO_DIR, "v3", "manifest_v3.json")
V1_MANIFEST = os.path.join(AUDIO_DIR, "manifest.json")
V2_MANIFEST = os.path.join(AUDIO_DIR, "v2", "manifest_v2.json")
_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def _run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True, creationflags=_NO_WINDOW)


def _check_manifest(manifest_path: str, base_dir: str, label: str) -> list[str]:
    failures: list[str] = []
    if not os.path.exists(manifest_path):
        msg = "[%s] FAIL manifest missing: %s" % (label, manifest_path)
        print(msg)
        failures.append(msg)
        return failures
    with open(manifest_path, "r", encoding="utf-8") as f:
        ref = json.load(f)
    rows = ref["sounds"]
    ok = 0
    for row in rows:
        path = os.path.join(base_dir, row["asset"])
        actual = sha256_file(path) if os.path.exists(path) else "<missing>"
        if actual == row["sha256"]:
            ok += 1
        else:
            msg = "[%s] FAIL %-24s expected=%s actual=%s" % (
                label,
                row["id"],
                row["sha256"],
                actual,
            )
            print(msg)
            failures.append(msg)
    print("[%s] SUMMARY %d/%d assets unchanged" % (label, ok, len(rows)))
    return failures


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default=DEFAULT_MANIFEST)
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--skip-v1v2", action="store_true")
    args = parser.parse_args()

    with open(args.manifest, "r", encoding="utf-8") as f:
        ref = json.load(f)
    rows = ref["sounds"]
    total = len(rows)
    failures: list[str] = []

    print("V3 reference manifest: %s (count=%d)" % (args.manifest, total))

    with tempfile.TemporaryDirectory(prefix="f35_v3_verify_full_") as full_dir:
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
                    row["id"],
                    row["sha256"],
                    actual,
                )
                print(msg)
                failures.append(msg)

        gen_manifest_path = os.path.join(full_dir, "manifest_v3.json")
        if os.path.exists(gen_manifest_path):
            with open(gen_manifest_path, "r", encoding="utf-8") as f:
                gen_manifest = json.load(f)
            if gen_manifest == ref:
                print("[FULL]  PASS manifest_v3 identical")
            else:
                msg = "[FULL]  FAIL manifest_v3 drifted from reference"
                print(msg)
                failures.append(msg)
        else:
            msg = "[FULL]  FAIL manifest_v3.json missing from full rebuild"
            print(msg)
            failures.append(msg)

        print("[FULL]  SUMMARY %d/%d SHA match" % (full_ok, total))

    with tempfile.TemporaryDirectory(prefix="f35_v3_verify_indep_") as indep_root:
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
                    row["id"],
                    row["sha256"],
                    actual,
                )
                print(msg)
                failures.append(msg)

        print("[INDEP] SUMMARY %d/%d SHA match" % (indep_ok, total))

    if not args.skip_v1v2:
        failures.extend(_check_manifest(V1_MANIFEST, AUDIO_DIR, "V1"))
        failures.extend(_check_manifest(V2_MANIFEST, os.path.join(AUDIO_DIR, "v2"), "V2"))

    if failures:
        print("VERDICT: FAIL (%d issue(s))" % len(failures))
        return 1
    print(
        "VERDICT: PASS (%d/%d full + %d/%d independent + V1/V2 unchanged)"
        % (total, total, total, total)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
