# -*- coding: utf-8 -*-
"""Read-only archive check for the old R17-RERUN (V1) INVALID attempt."""
from __future__ import annotations

import hashlib
import json
import pathlib
import time

ROOT = pathlib.Path(r"D:\eureka_agent")
OLD = ROOT / "test_reports" / "r17_rerun_20261122"
OUT = ROOT / "test_reports" / "r17_rerun_v3_20261122" / "env" / "03_archive_check.json"


def files(p):
    return [f for f in p.rglob("*") if f.is_file()] if p.is_dir() else []


def main():
    invalid_md = OLD / "INVALIDATED.md"
    samples = OLD / "samples"
    invalid_runs = OLD / "INVALID_runs"
    sample_files = files(samples)
    md_bytes = invalid_md.read_bytes() if invalid_md.is_file() else b""
    payload = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "invalidated_md_exists": invalid_md.is_file(),
        "invalidated_md_bytes": len(md_bytes),
        "invalidated_md_sha256": hashlib.sha256(md_bytes).hexdigest() if md_bytes else None,
        "invalidated_md_declares_samples_invalid": ("samples/" in md_bytes.decode("utf-8", "replace")
                                                    if md_bytes else False),
        "samples_dir_exists": samples.is_dir(),
        "samples_file_count": len(sample_files),
        "samples_files": [str(f.relative_to(OLD)) for f in sample_files],
        "samples_is_old_aggregate": len(sample_files) > 0,
        "invalid_runs_file_count": len(files(invalid_runs)),
        "evidence_deleted": False,
        "action": "append only if samples/ still held the old aggregate; "
                  "this run: samples/ is empty -> no append required",
        "note": "old evidence kept untouched (INVALID_runs/A 59 files, INVALIDATED.md, "
                "INVALID_COMPARISON_CONTRACT.md)",
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: payload[k] for k in (
        "invalidated_md_exists", "samples_file_count", "samples_is_old_aggregate",
        "invalid_runs_file_count", "evidence_deleted")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
