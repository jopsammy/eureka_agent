# -*- coding: utf-8 -*-
"""VERIFY-F35-V2 / B2: run >=3 sounds_v2/gen_<id>.py individually, SHA vs manifest_v2 rows."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

SPOT_IDS = ["action_success", "question_asked", "root_pacing", "tool_failed"]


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
    with open(os.path.join(audio, "v2", "manifest_v2.json"), "r", encoding="utf-8") as f:
        ref = json.load(f)
    by_id = {r["id"]: r for r in ref["sounds"]}

    os.makedirs(args.log_dir, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="f35v2_spot_")
    records = []
    try:
        for sid in SPOT_IDS:
            script = os.path.join(args.module_dir, "scripts", "sounds_v2", "gen_%s.py" % sid)
            out_dir = os.path.join(tmp, sid)
            olog = os.path.join(args.log_dir, "%s_stdout.log" % sid)
            elog = os.path.join(args.log_dir, "%s_stderr.log" % sid)
            with open(olog, "wb") as o, open(elog, "wb") as e:
                proc = subprocess.run([sys.executable, script, "--out", out_dir],
                                      stdout=o, stderr=e, timeout=120)
            row = by_id[sid]
            p = os.path.join(out_dir, row["asset"])
            actual = sha256_file(p) if os.path.exists(p) else None
            records.append({
                "id": sid,
                "script": script,
                "exit_code": proc.returncode,
                "asset_exists": os.path.exists(p),
                "expected": row["sha256"],
                "actual": actual,
                "match": actual == row["sha256"],
                "stdout": open(olog, "rb").read().decode("utf-8", "replace")[-1000:],
                "stderr": open(elog, "rb").read().decode("utf-8", "replace")[-2000:],
            })
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    ok = sum(1 for r in records if r["match"] and r["exit_code"] == 0)
    result = {
        "probe": "B2_spot_individual",
        "python": sys.executable,
        "spot_ids": SPOT_IDS,
        "records": records,
        "match": ok,
        "total": len(SPOT_IDS),
        "PASS": ok == len(SPOT_IDS),
    }
    with open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({"match": ok, "total": len(SPOT_IDS),
                      "exit_codes": {r["id"]: r["exit_code"] for r in records},
                      "PASS": result["PASS"]}, ensure_ascii=False))
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
