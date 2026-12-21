# -*- coding: utf-8 -*-
"""VERIFY-F35-V2 / B1: full V2 rebuild by me (gen_soundscape_v2.py --out <tmp>) + SHA vs manifest_v2."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--module-dir", default=r"D:\eureka_agent\modules\模块15_音景资产")
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--log-dir", required=True)
    args = ap.parse_args()

    audio = os.path.join(args.module_dir, "assets", "audio")
    ref_manifest_path = os.path.join(audio, "v2", "manifest_v2.json")
    driver = os.path.join(args.module_dir, "scripts", "gen_soundscape_v2.py")

    with open(ref_manifest_path, "r", encoding="utf-8") as f:
        ref = json.load(f)
    rows = ref["sounds"]

    tmp = tempfile.mkdtemp(prefix="f35v2_full_")
    os.makedirs(args.log_dir, exist_ok=True)
    out_log = os.path.join(args.log_dir, "driver_stdout.log")
    err_log = os.path.join(args.log_dir, "driver_stderr.log")
    try:
        with open(out_log, "wb") as o, open(err_log, "wb") as e:
            proc = subprocess.run([sys.executable, driver, "--out", tmp],
                                  stdout=o, stderr=e, timeout=240)
        exit_code = proc.returncode

        ok = 0
        details = []
        failures = []
        for row in rows:
            p = os.path.join(tmp, row["asset"])
            actual = sha256_file(p) if os.path.exists(p) else None
            match = (actual == row["sha256"])
            if match:
                ok += 1
            else:
                failures.append({"id": row["id"], "expected": row["sha256"], "actual": actual})
            details.append({"id": row["id"], "asset": row["asset"], "match": match, "sha256": actual,
                            "bytes": os.path.getsize(p) if os.path.exists(p) else None})

        gen_manifest_path = os.path.join(tmp, "manifest_v2.json")
        manifest_parsed_equal = None
        manifest_bytes_equal = None
        if os.path.exists(gen_manifest_path):
            with open(gen_manifest_path, "r", encoding="utf-8") as f:
                gen = json.load(f)
            manifest_parsed_equal = (gen == ref)
            manifest_bytes_equal = (sha256_file(gen_manifest_path) == sha256_file(ref_manifest_path))
            gen_manifest_sha = sha256_file(gen_manifest_path)
        else:
            gen_manifest_sha = None
        notices_exists = os.path.exists(os.path.join(tmp, "THIRD_PARTY_NOTICES.md"))
        wav_files = sorted(n for n in os.listdir(tmp) if n.lower().endswith(".wav"))

        result = {
            "probe": "B1_full_rebuild",
            "python": sys.executable,
            "driver": driver,
            "tmp_out": tmp,
            "driver_exit_code": exit_code,
            "driver_stdout": open(out_log, "rb").read().decode("utf-8", "replace")[-2000:],
            "driver_stderr": open(err_log, "rb").read().decode("utf-8", "replace")[-4000:],
            "sha_match": ok,
            "sha_total": len(rows),
            "failures": failures,
            "details": details,
            "generated_wav_count": len(wav_files),
            "generated_manifest_parsed_equal": manifest_parsed_equal,
            "generated_manifest_bytes_equal": manifest_bytes_equal,
            "reference_manifest_sha": sha256_file(ref_manifest_path),
            "generated_manifest_sha": gen_manifest_sha,
            "third_party_notices_exists": notices_exists,
            "PASS": bool(exit_code == 0 and ok == len(rows) and manifest_parsed_equal is True
                         and len(wav_files) == len(rows)),
        }
        with open(args.out_json, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(json.dumps({"driver_exit_code": exit_code, "sha_match": ok, "sha_total": len(rows),
                          "generated_wav_count": len(wav_files),
                          "manifest_parsed_equal": manifest_parsed_equal,
                          "manifest_bytes_equal": manifest_bytes_equal,
                          "PASS": result["PASS"]}, ensure_ascii=False))
        return 0 if result["PASS"] else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
