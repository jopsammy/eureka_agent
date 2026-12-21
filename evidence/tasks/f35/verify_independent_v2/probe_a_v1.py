# -*- coding: utf-8 -*-
"""VERIFY-F35-V2 / A: V1 assets unchanged (independent SHA-256) + HTML presence."""
from __future__ import annotations

import argparse
import hashlib
import json
import os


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
    args = ap.parse_args()

    audio = os.path.join(args.module_dir, "assets", "audio")
    v1_manifest_path = os.path.join(audio, "manifest.json")
    v2_manifest_path = os.path.join(audio, "v2", "manifest_v2.json")

    with open(v1_manifest_path, "r", encoding="utf-8") as f:
        v1 = json.load(f)
    rows = v1["sounds"]

    ok = 0
    details = []
    failures = []
    for row in rows:
        path = os.path.join(audio, row["asset"])
        exists = os.path.exists(path)
        actual = sha256_file(path) if exists else None
        match = (actual == row["sha256"])
        if match:
            ok += 1
        else:
            failures.append({"id": row["id"], "asset": row["asset"],
                             "expected": row["sha256"], "actual": actual, "exists": exists})
        details.append({"id": row["id"], "asset": row["asset"], "match": match,
                        "sha256": actual, "bytes": os.path.getsize(path) if exists else None})

    v1_html = os.path.join(args.module_dir, "REVIEW.html")
    v2_html = os.path.join(args.module_dir, "REVIEW_V2.html")
    v1_size = os.path.getsize(v1_html) if os.path.exists(v1_html) else None
    v2_size = os.path.getsize(v2_html) if os.path.exists(v2_html) else None

    # total V1 audio bytes (only the 20 f35_*.wav, exclude manifest/notices)
    v1_bytes = sum(os.path.getsize(os.path.join(audio, r["asset"])) for r in rows)

    result = {
        "probe": "A_v1_unchanged",
        "python": os.sys.executable,
        "v1_manifest": v1_manifest_path,
        "v1_manifest_sha256": sha256_file(v1_manifest_path),
        "v1_manifest_count": len(rows),
        "v1_audio_sha_match": ok,
        "v1_audio_sha_total": len(rows),
        "v1_audio_total_bytes": v1_bytes,
        "failures": failures,
        "details": details,
        "review_html_exists": os.path.exists(v1_html),
        "review_html_bytes": v1_size,
        "review_v2_html_exists": os.path.exists(v2_html),
        "review_v2_html_bytes": v2_size,
        "html_sizes_differ": (v1_size is not None and v2_size is not None and v1_size != v2_size),
        "PASS": bool(ok == len(rows) and os.path.exists(v1_html) and v1_size and v2_size and v1_size != v2_size),
    }
    with open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: result[k] for k in (
        "v1_audio_sha_match", "v1_audio_sha_total", "review_html_bytes",
        "review_v2_html_bytes", "html_sizes_differ", "PASS")}, ensure_ascii=False))
    return 0 if result["PASS"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
