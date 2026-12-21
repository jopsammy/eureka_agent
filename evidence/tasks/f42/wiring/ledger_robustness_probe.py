# -*- coding: utf-8 -*-
"""f42 7G-2 证据探针：真账本副本折叠 vs 手工修复结果（只读副本，不碰真账本）。

代码级时间墙：deadline.run_with_wall(40s)。
产物：evidence/ledger_robustness/probe.json + submission_repairs.jsonl（副本目录）。
"""
import hashlib
import json
import os
import shutil
import sys

ROOT = r"D:\eureka_agent"
HARNESS = os.path.join(ROOT, "test_reports", "f42", "_harness")
sys.path.insert(0, HARNESS)
sys.path.insert(0, os.path.join(ROOT, "modules"))
from deadline import Deadline, run_with_wall  # noqa: E402

DATA = os.path.join(ROOT, "modules", "模块3_控制面闸门", "data")
CURRENT = os.path.join(DATA, "submission_events.jsonl")
PRE = CURRENT + ".bak_20261127_pre_repair"
OUT = os.path.join(ROOT, "test_reports", "f42", "wiring", "evidence", "ledger_robustness")
TARGET = "gn004-prokaryon-lease-heartbeat-20261127-01"


def sha256(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def main():
    d = Deadline(30.0, label="ledger-robustness-probe", iterations_cap=100)
    from 模块3_控制面闸门.submission_store import SubmissionStore, SubmissionStoreError

    work = os.path.join(OUT, "work")
    if os.path.isdir(work):
        shutil.rmtree(work)
    os.makedirs(work)
    fold_copy = os.path.join(work, "pre_repair_fold.jsonl")
    manual_copy = os.path.join(work, "current_manual.jsonl")
    shutil.copyfile(PRE, fold_copy)
    shutil.copyfile(CURRENT, manual_copy)

    result = {
        "target": TARGET,
        "current_ledger": {"path": CURRENT, "sha256": sha256(CURRENT), "bytes": os.path.getsize(CURRENT)},
        "pre_repair_backup": {"path": PRE, "sha256": sha256(PRE), "bytes": os.path.getsize(PRE)},
    }
    d.check()
    strict_raised = None
    try:
        SubmissionStore(fold_copy, strict=True)
        strict_raised = False
    except SubmissionStoreError as exc:
        strict_raised = str(exc)
    result["red_strict_on_pre_repair_copy"] = strict_raised

    d.check()
    folded = SubmissionStore(fold_copy)
    manual = SubmissionStore(manual_copy, strict=True)
    result["green_tolerant_load_report"] = folded.load_report
    result["fold_matches_manual"] = folded._projection == manual._projection
    result["target_projection"] = {
        "status": folded.snapshot(TARGET)["status"],
        "version": folded.snapshot(TARGET)["version"],
    }
    repairs_path = folded.load_report["repair_log_path"]
    reparirecords = []
    if os.path.isfile(repairs_path):
        with open(repairs_path, encoding="utf-8") as fh:
            reparirecords = [json.loads(line) for line in fh if line.strip()]
    result["repair_records"] = reparirecords

    d.check()
    second = SubmissionStore(fold_copy)
    result["idempotent_projection"] = second._projection == folded._projection
    result["idempotent_repair_count_unchanged"] = second.load_report["repairs"] == folded.load_report["repairs"]
    result["deadline"] = d.summary()

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "probe.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print(json.dumps({k: result[k] for k in (
        "fold_matches_manual", "target_projection", "red_strict_on_pre_repair_copy",
        "idempotent_projection", "idempotent_repair_count_unchanged",
    )}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    run_with_wall(main, 40.0, hard_exit=True, exit_code=124, label="ledger-robustness-probe")
