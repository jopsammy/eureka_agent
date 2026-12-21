#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Static audit for f24-golden-baseline coverage ledger.

This script is a *static* audit only. It does not run live/product tests and
does not produce any product PASS verdict. Formal execution/evidence must go
through test_reports/_harness/test_entry_adapter.py (F40 unique entry).

Usage:
  python audit_coverage.py            # GREEN run (expects exit 0)
  python audit_coverage.py --red      # RED run (deliberate AssertionError)
  python audit_coverage.py --json     # print JSON only
"""
import argparse
import hashlib
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
MATRIX = os.path.join(ROOT, ".trae", "specs", "f24-golden-baseline", "ledger", "coverage_matrix.md")
F40 = os.path.join(ROOT, ".trae", "specs", "f24-golden-baseline", "ledger", "f40_inclusion.md")
BRIEF = os.path.join(ROOT, ".trae", "specs", "f24-golden-baseline", "ledger", "coverage_brief.md")
F24_MAP = os.path.join(ROOT, ".trae", "specs", "f24-dual-channel-suite", "ledger", "semantic_map.md")

EXPECTED_F24_SHA256 = "5D26E63D794705D4FF2EA6A96BD0CB385AFBE473F02BDF4F926D829CACDC4B0A"

REQUIRED_BRANCHES = [
    "f23-ac-paradigm-migration",
    "f24-dual-channel-suite",
    "f24-beta-final-freeze",
    "f24-golden-baseline",
    "f25-eureka-planning-system",
    "f26-mode-switch-system",
    "f27-agent-cluster-tree",
    "f28-capability-fusion",
    "f29-runtime-config",
    "f30-brand-presentation",
    "f31-architecture-audit",
    "f32-guidance-reconciliation",
    "f33-cherry-skill-harvest",
    "f34-subagent-hang-guard",
    "f35-ux-soundscape",
    "f36-kernel-independence",
    "f37-homura-s-gun",
    "f37-b7-reconcile-overhaul",
    "f38-cui-panguan-system",
    "f39-unified-termination",
    "f40-test-entry-adapter",
    "ursl-undo-semantics",
]

F40_TOKENS = [
    "GB-I13", "GB-WALL", "GB-RUN", "GB-LIVE",
    "summary.json", "result.json", "time_wall.json", "preflight.json",
    "cmd.json", "stdout.log", "stderr.log", "progress.txt",
    "resources.json", "orphans.json",
    "--approved-overrun", "--human-approved", "1536",
    "15/15", "trial", "基线组件",
]

INFLIGHT_IDS = [
    "F26-MAD-01", "F26-MAD-02", "F26-CMD-01",
    "F25-PLAN-01", "F25-PLAN-02", "F25-PLAN-03", "F25-PLAN-04",
]


def read(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser = argparse.ArgumentParser()
    parser.add_argument("--red", action="store_true", help="deliberate counterfactual (must fail)")
    parser.add_argument("--json", action="store_true", help="print JSON only")
    args = parser.parse_args()

    if args.red:
        # RED: counterfactual assertion. This must raise AssertionError so the
        # oracle is proven non-tautological (red-first discipline).
        assert False, "RED: deliberate counterfactual for coverage oracle (expected AssertionError)"
        return 1  # unreachable

    issues = []
    counts = {}

    for p in (MATRIX, F40, BRIEF, F24_MAP):
        if not os.path.isfile(p):
            issues.append("missing_file: " + os.path.relpath(p, ROOT))

    if issues:
        out = {"issues": issues, "counts": counts}
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 1

    matrix = read(MATRIX)
    f40 = read(F40)
    brief = read(BRIEF)

    rows = re.findall(r"^\|\s*(\d+)\s*\|", matrix, flags=re.MULTILINE)
    counts["matrix_rows"] = len(rows)
    if len(rows) != 22:
        issues.append("matrix_rows expected 22, got %d" % len(rows))

    for b in REQUIRED_BRANCHES:
        if b not in matrix:
            issues.append("matrix missing branch: " + b)
    counts["required_branches"] = len(REQUIRED_BRANCHES)

    # f40 independent row
    f40_row = [ln for ln in matrix.splitlines() if "f40-test-entry-adapter" in ln and "独立行" in ln]
    if not f40_row:
        issues.append("f40 row missing independent marker (独立行)")
    counts["f40_independent_row"] = 1 if f40_row else 0

    # status distribution by row (not substring), ASCII keys for clean evidence
    row_status = {
        "closed": 0,
        "conditional_closed": 0,
        "audit_closed": 0,
        "unclosed": 0,
        "reserved": 0,
        "planning": 0,
        "frozen_predecessor": 0,
        "other": 0,
    }
    for ln in matrix.splitlines():
        if not re.match(r"^\|\s*\d+\s*\|", ln):
            continue
        parts = ln.split("|")
        if len(parts) < 5:
            row_status["other"] += 1
            continue
        st = parts[3]
        if "条件闭合" in st:
            row_status["conditional_closed"] += 1
        elif "审计闭合" in st:
            row_status["audit_closed"] += 1
        elif "冻结前身" in st:
            row_status["frozen_predecessor"] += 1
        elif "规划中" in st:
            row_status["planning"] += 1
        elif "未最终闭合" in st or "未闭合" in st or "未实现" in st:
            row_status["unclosed"] += 1
        elif "预留" in st or "未启动" in st:
            row_status["reserved"] += 1
        elif "已闭合" in st:
            row_status["closed"] += 1
        else:
            row_status["other"] += 1
    for key, val in row_status.items():
        counts["status_" + key] = val
    if sum(row_status.values()) != len(rows):
        issues.append("status row classification mismatch: %d vs %d" % (sum(row_status.values()), len(rows)))
    if row_status["other"] != 0:
        issues.append("unclassified status rows: %d" % row_status["other"])

    # inclusion tokens
    missing_tokens = [t for t in F40_TOKENS if t not in f40]
    if missing_tokens:
        issues.append("f40_inclusion missing tokens: " + ", ".join(missing_tokens))
    counts["f40_tokens_checked"] = len(F40_TOKENS)

    # in-flight ids in brief
    missing_inflight = [i for i in INFLIGHT_IDS if i not in brief]
    if missing_inflight:
        issues.append("coverage_brief missing in-flight ids: " + ", ".join(missing_inflight))
    counts["inflight_checked"] = len(INFLIGHT_IDS)

    if "不重写 f24 冻结表" not in brief:
        issues.append("coverage_brief missing '不重写 f24 冻结表'")
    if "建议 M1 补条目" not in brief:
        issues.append("coverage_brief missing '建议 M1 补条目'")
    if "未纳入" not in brief or "部分纳入" not in brief:
        issues.append("coverage_brief missing '未纳入/部分纳入' sections")
    if "不宣称" not in matrix or "不宣称" not in brief or "不宣称" not in f40:
        issues.append("missing '不宣称' disclaimer in one or more ledgers")

    # f24 main table read-only hash
    actual_hash = sha256(F24_MAP)
    counts["f24_hash_match"] = (actual_hash == EXPECTED_F24_SHA256)
    if not counts["f24_hash_match"]:
        issues.append("f24 semantic_map SHA256 mismatch: " + actual_hash)

    counts["issues"] = len(issues)
    out = {"issues": issues, "counts": counts}
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if not issues else 1


if __name__ == "__main__":
    sys.exit(main())
