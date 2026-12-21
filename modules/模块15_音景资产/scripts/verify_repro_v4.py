# -*- coding: utf-8 -*-
"""Reproduction verifier for the f35 **V4 candidate** soundscape assets.

Five independent checks (each shells out to a fresh Python process):

  1. FULL   — run ``scripts/gen_soundscape_v4.py --out <tmp>`` and compare all
              22 WAV SHA-256 values (plus the regenerated manifest) with the V4
              reference manifest.
  2. INDEP  — run each ``scripts/sounds_v4/gen_<sound_id>.py --out <tmp>`` in its
              own subprocess and compare that WAV SHA-256 with its manifest row.
  3. FROZEN — for the 8 frozen cues, prove the V4 WAV SHA-256 equals the V3 WAV
              SHA-256 (and equals the V3 manifest row).
  4. V1/V2  — hash the V1 (20) and V2 (22) WAVs and compare against their frozen
              manifests.
  5. V3     — hash the V3 (22) WAVs and compare against the V3 manifest.

Usage:
  python modules/模块15_音景资产/scripts/verify_repro_v4.py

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
DRIVER = os.path.join(SCRIPTS_DIR, "gen_soundscape_v4.py")
SOUNDS_DIR = os.path.join(SCRIPTS_DIR, "sounds_v4")
AUDIO_DIR = os.path.join(MODULE_DIR, "assets", "audio")
DEFAULT_MANIFEST = os.path.join(AUDIO_DIR, "v4", "manifest_v4.json")
V3_MANIFEST = os.path.join(AUDIO_DIR, "v3", "manifest_v3.json")
V1_MANIFEST = os.path.join(AUDIO_DIR, "manifest.json")
V2_MANIFEST = os.path.join(AUDIO_DIR, "v2", "manifest_v2.json")
_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def progress(msg: str) -> None:
    line = "PROGRESS " + json.dumps({"phase": msg}, ensure_ascii=False)
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if path:
        try:
            with open(path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError:
            pass
    print(line, flush=True)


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
    parser.add_argument("--skip-v1v2v3", action="store_true")
    args = parser.parse_args()

    with open(args.manifest, "r", encoding="utf-8") as f:
        ref = json.load(f)
    rows = ref["sounds"]
    total = len(rows)
    frozen_ids = list(ref.get("frozenIds") or [])
    failures: list[str] = []

    print("V4 reference manifest: %s (count=%d, frozen=%d)" % (args.manifest, total, len(frozen_ids)))

    with open(V3_MANIFEST, "r", encoding="utf-8") as f:
        v3 = json.load(f)
    v3_by_id = {r["id"]: r for r in v3["sounds"]}

    with tempfile.TemporaryDirectory(prefix="f35_v4_verify_full_") as full_dir:
        _run([args.python, DRIVER, "--out", full_dir])
        progress("full:driver_done")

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

        gen_manifest_path = os.path.join(full_dir, "manifest_v4.json")
        if os.path.exists(gen_manifest_path):
            with open(gen_manifest_path, "r", encoding="utf-8") as f:
                gen_manifest = json.load(f)
            if gen_manifest == ref:
                print("[FULL]  PASS manifest_v4 identical")
            else:
                msg = "[FULL]  FAIL manifest_v4 drifted from reference"
                print(msg)
                failures.append(msg)
        else:
            msg = "[FULL]  FAIL manifest_v4.json missing from full rebuild"
            print(msg)
            failures.append(msg)

        print("[FULL]  SUMMARY %d/%d SHA match" % (full_ok, total))
        progress("full:done")

    with tempfile.TemporaryDirectory(prefix="f35_v4_verify_indep_") as indep_root:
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
            progress("indep:" + row["id"])

        print("[INDEP] SUMMARY %d/%d SHA match" % (indep_ok, total))
        progress("indep:done")

    # FROZEN: V4 == V3 (asset SHA and manifest row SHA).
    frozen_ok = 0
    v4_by_id = {r["id"]: r for r in rows}
    for sid in frozen_ids:
        v4row = v4_by_id.get(sid)
        v3row = v3_by_id.get(sid)
        if not v4row or not v3row:
            msg = "[FROZEN] FAIL %-24s missing V3 or V4 row" % sid
            print(msg)
            failures.append(msg)
            continue
        v4path = os.path.join(AUDIO_DIR, "v4", v4row["asset"])
        v3path = os.path.join(AUDIO_DIR, "v3", v3row["asset"])
        s4 = sha256_file(v4path) if os.path.exists(v4path) else "<missing>"
        s3 = sha256_file(v3path) if os.path.exists(v3path) else "<missing>"
        if s4 == s3 and s4 == v3row["sha256"]:
            frozen_ok += 1
            print("[FROZEN] PASS %-23s %s" % (sid, s4))
        else:
            msg = "[FROZEN] FAIL %-23s v4=%s v3=%s v3manifest=%s" % (
                sid,
                s4,
                s3,
                v3row["sha256"],
            )
            print(msg)
            failures.append(msg)
    print("[FROZEN] SUMMARY %d/%d V4==V3" % (frozen_ok, len(frozen_ids)))

    if not args.skip_v1v2v3:
        failures.extend(_check_manifest(V1_MANIFEST, AUDIO_DIR, "V1"))
        failures.extend(_check_manifest(V2_MANIFEST, os.path.join(AUDIO_DIR, "v2"), "V2"))
        failures.extend(_check_manifest(V3_MANIFEST, os.path.join(AUDIO_DIR, "v3"), "V3"))

    if failures:
        print("VERDICT: FAIL (%d issue(s))" % len(failures))
        return 1
    print(
        "VERDICT: PASS (%d/%d full + %d/%d independent + %d/%d frozen V4==V3 + V1/V2/V3 unchanged)"
        % (total, total, total, total, frozen_ok, len(frozen_ids))
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
