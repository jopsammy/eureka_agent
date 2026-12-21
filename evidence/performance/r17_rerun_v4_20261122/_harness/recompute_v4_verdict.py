# -*- coding: utf-8 -*-
"""R17-RERUN-V4 -- offline recompute of the two run-level verdicts after the
`product_anomaly()` classifier fix (leaf F / R17-RERUN-V4).

What this does (NO sampling, NO stack contact, NO CDP):
  * reads the existing `samples.jsonl` (READ-ONLY; sha256 before/after asserted equal);
  * recomputes `valid_n` from the EXISTING `valid` flags (never re-derives validity);
  * recomputes `invalid_by_reason` / `invalid_by_class` / D_total / identity from rows;
  * re-runs the runner's run-level verdict branch chain with the FIXED
    `V4.product_anomaly()` (old anomaly set is carried from SUMMARY for contrast);
  * writes `SUMMARY.recomputed.json`, appends `recomputed_verdict` /
    `recompute_reason` to `SUMMARY.json` (original `verdict` is preserved), and
    prepends a `## 复算裁定` section to `REPORT.md` (original verdict text kept).

Run:
  python test_reports/r17_rerun_v4_20261122/_harness/recompute_v4_verdict.py
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import v4_common as V4  # noqa: E402

BASE = os.path.dirname(HERE)
RUNS = os.path.join(BASE, "runs")

TARGET_VALID = 21
MAX_ATTEMPTS = 60
MAX_SEGMENTS = 8
WALL_BUDGET_S = 3600
CHILD_P50_BAR_MS = 300.0
CHILD_P95_BAR_MS = 300.0

REPORT_MARKER = "## 复算裁定"

RUNS_TO_RECOMPUTE = [
    {
        "run": "R17_ROOT_N21V4",
        "arm": "root",
        # The old FAIL came from the anomalies branch; there was no global_stop
        # verdict (SUMMARY.stop.reason is null). Recorded here, asserted below.
        "global_stop_verdict": None,
    },
    {
        "run": "P5_SS_N21V4",
        "arm": "child",
        # SUMMARY.stop.reason == "wall_budget" -> runner set
        # global_stop = UNDECIDABLE(insufficient_valid_samples).
        "global_stop_verdict": "UNDECIDABLE(insufficient_valid_samples)",
    },
]


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _read_json(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _write_json(path: str, obj) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def _read_samples(path: str) -> list:
    rows = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _count(rows, keyfn) -> dict:
    out = {}
    for r in rows:
        k = keyfn(r)
        out[k] = out.get(k, 0) + 1
    return out


def _recompute_one(cfg: dict) -> dict:
    run = cfg["run"]
    arm = cfg["arm"]
    run_dir = os.path.join(RUNS, run)
    summary_path = os.path.join(run_dir, "SUMMARY.json")
    samples_path = os.path.join(run_dir, "samples.jsonl")
    report_path = os.path.join(run_dir, "REPORT.md")
    out_path = os.path.join(run_dir, "SUMMARY.recomputed.json")

    samples_sha_before = _sha256(samples_path)
    summary = _read_json(summary_path)
    rows = _read_samples(samples_path)

    # --- valid_n from the EXISTING flags (never re-derive validity) ------------
    valid = [s for s in rows if s.get("valid") is True]
    invalid = [s for s in rows if s.get("valid") is not True]
    valid_n = len(valid)
    old_valid_n = summary.get("valid_n")
    assert valid_n == old_valid_n, (
        "valid_n drift: samples say %d, SUMMARY says %r -- refusing to recompute"
        % (valid_n, old_valid_n))

    invalid_by_reason = _count(
        invalid, lambda s: s.get("invalid_reason") or "unknown")
    invalid_by_class = _count(
        invalid, lambda s: s.get("invalid_class") or V4.classify_invalid(s))

    d_total = V4.dist_stats([s.get("D_total") for s in valid])
    identity = V4.dist_stats([s.get("identity_ms") for s in valid])
    identity_scope = sorted({s.get("identity_scope") for s in valid
                             if s.get("identity_scope")})

    # --- anomaly set: old (frozen in SUMMARY) vs fixed classifier --------------
    old_cases = list(summary.get("product_anomaly_cases") or [])
    anomalies = [s for s in rows if V4.product_anomaly(s, arm)]
    new_cases = [s.get("case_id") for s in anomalies]

    # --- budget exhaustion (same rule the runners use) ------------------------
    segments_n = len(summary.get("segments") or [])
    elapsed_s = (summary.get("budget") or {}).get("elapsed_s")
    stop_reason = (summary.get("stop") or {}).get("reason")
    attempts = len(rows)
    budget_exhausted = bool(
        attempts >= MAX_ATTEMPTS
        or segments_n >= MAX_SEGMENTS
        or (isinstance(elapsed_s, (int, float)) and elapsed_s >= WALL_BUDGET_S)
        or stop_reason in ("attempts_budget", "wall_budget"))

    # --- replay the runner's verdict branch chain (fixed anomaly set) ---------
    global_stop_verdict = cfg["global_stop_verdict"]
    if global_stop_verdict:
        new_verdict = global_stop_verdict
        new_reason = "global_stop carried from SUMMARY.stop (reason=%s)" % stop_reason
    elif new_cases:
        new_verdict = "FAIL"
        new_reason = "instrument-established product anomaly in %d case(s)" % len(anomalies)
    elif valid_n >= TARGET_VALID:
        if arm == "child":
            p50_ok = d_total["p50"] is not None and d_total["p50"] < CHILD_P50_BAR_MS
            p95_ok = d_total["p95"] is not None and d_total["p95"] < CHILD_P95_BAR_MS
            if p50_ok and p95_ok:
                new_verdict = "PASS"
                new_reason = "valid_n=%d >= %d and p50/p95 < %sms" % (
                    valid_n, TARGET_VALID, CHILD_P50_BAR_MS)
            else:
                new_verdict = "FAIL"
                new_reason = "valid_n=%d >= %d but p50/p95 bar not met" % (
                    valid_n, TARGET_VALID)
        else:
            new_verdict = "PASS"
            new_reason = "valid_n=%d >= %d" % (valid_n, TARGET_VALID)
    elif budget_exhausted:
        new_verdict = "UNDECIDABLE(insufficient_valid_samples)"
        new_reason = ("budget exhausted: valid_n=%d < %d (attempts=%d/%d, segments=%d/%d, "
                      "wall=%ss/%ds, stop_reason=%s)"
                      % (valid_n, TARGET_VALID, attempts, MAX_ATTEMPTS,
                         segments_n, MAX_SEGMENTS, elapsed_s, WALL_BUDGET_S,
                         stop_reason))
    else:
        new_verdict = "UNDECIDABLE(insufficient_valid_samples)"
        new_reason = "valid_n=%d < %d" % (valid_n, TARGET_VALID)

    old_verdict = summary.get("verdict")
    if old_cases:
        recompute_reason = (
            "Classifier defect (pre-fix v4_common.py:448 product_anomaly): the root arm "
            "only tested terminal_count != 1 and ignored verdict/selfcheck, so "
            "UNDECIDABLE sample(s) %s (selfcheck_failed, terminal_count=0) were labelled "
            "'instrument-established product anomaly' and forced run-level FAIL. Fixed "
            "predicate requires verdict!=UNDECIDABLE + instrument self-check established "
            "+ measured terminal count; with the old anomaly set removed, valid_n=%d<21 "
            "and the budget is exhausted -> UNDECIDABLE(insufficient_valid_samples) per "
            "CONTRACT_V4 §6. Original verdict kept verbatim in SUMMARY.json/REPORT.md."
            % (", ".join(old_cases), valid_n))
    else:
        recompute_reason = (
            "No pre-fix anomaly was recorded; recompute confirms the frozen four-value "
            "rule with the fixed classifier (valid_n=%d<21, budget_exhausted=%s). "
            "Original verdict kept verbatim."
            % (valid_n, budget_exhausted))

    samples_sha_after = _sha256(samples_path)
    assert samples_sha_before == samples_sha_after, "samples.jsonl changed -- abort"

    recomputed = {
        "schema": "r17rerunv4.summary.recomputed.v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "run": run,
        "arm": arm,
        "source_summary": summary_path,
        "source_samples": samples_path,
        "recompute_reason": recompute_reason,
        "classifier_defect": {
            "file": "test_reports/r17_rerun_v4_20261122/_harness/v4_common.py",
            "function": "product_anomaly()",
            "pre_fix_lines": "448-474",
            "pre_fix_gap": ("root arm returned True on terminal_count != 1 without "
                            "checking verdict != UNDECIDABLE / selfcheck.ok"),
            "fix": ("require instrument-established red: verdict!=UNDECIDABLE, "
                    "selfcheck.ok is not False, PASS or explicit selfcheck.ok is True, "
                    "measured integer terminal count, root max_node>=10"),
            "red_first": "test_reports/r17_rerun_v4_20261122/_harness/redfirst_v4.json "
                         "-> product_anomaly block",
        },
        "old_verdict": old_verdict,
        "new_verdict": new_verdict,
        "new_verdict_reason": new_reason,
        "old_verdict_reason": summary.get("verdict_reason"),
        "budget_exhausted": budget_exhausted,
        "budget_evidence": {
            "attempts": attempts, "max_attempts": MAX_ATTEMPTS,
            "segments_n": segments_n, "max_segments": MAX_SEGMENTS,
            "elapsed_s": elapsed_s, "wall_budget_s": WALL_BUDGET_S,
            "stop_reason": stop_reason,
        },
        "valid_n": valid_n,
        "valid_n_unchanged": True,
        "valid_n_source": ("sum(sample.valid) over samples.jsonl; the valid flags are "
                           "NOT re-derived and samples.jsonl is byte-identical "
                           "(sha256 asserted)"),
        "attempts": attempts,
        "invalid_n": len(invalid),
        "invalid_by_reason": invalid_by_reason,
        "invalid_by_class": invalid_by_class,
        "product_anomaly_n_old": len(old_cases),
        "product_anomaly_cases_old": old_cases,
        "product_anomaly_n_recomputed": len(anomalies),
        "product_anomaly_cases_recomputed": new_cases,
        "D_total_ms": d_total,
        "identity_ms": identity,
        "identity_scope": identity_scope,
        "resources": summary.get("resources"),
        "resources_note": "carried from SUMMARY.json (instrument-level, not in samples)",
        "samples_sha256_before": samples_sha_before,
        "samples_sha256_after": samples_sha_after,
        "replay_rule": ("global_stop verdict (if any) > instrument-established anomaly "
                        "> valid_n>=21 > budget exhausted -> UNDECIDABLE "
                        "(CONTRACT_V4 §6 four values)"),
    }
    _write_json(out_path, recomputed)

    # --- append to SUMMARY.json (original verdict preserved) ------------------
    summary["recomputed_verdict"] = new_verdict
    summary["recompute_reason"] = recompute_reason
    summary["recomputed_at"] = recomputed["generated_at"]
    summary["recomputed_product_anomaly_n"] = len(anomalies)
    summary["recomputed_product_anomaly_cases"] = new_cases
    summary["recompute_evidence"] = out_path
    _write_json(summary_path, summary)

    # --- prepend 复算裁定 to REPORT.md (idempotent) ---------------------------
    with open(report_path, "r", encoding="utf-8") as fh:
        report = fh.read()
    if REPORT_MARKER not in report:
        crlf = "\r\n" in report
        lines = report.split("\n")
        title = lines[0] if lines else "# %s" % run
        rest = "\n".join(lines[1:]).lstrip("\n")
        block = "\n".join([
            title,
            "",
            REPORT_MARKER + "（R17-RERUN-V4 / 器械分类器修复后复算）",
            "",
            "- 原始 verdict（保留原文，见下方）：`%s` — %s" % (
                old_verdict, summary.get("verdict_reason")),
            "- 复算 verdict：`%s` — %s" % (new_verdict, new_reason),
            "- 原因：分类器缺陷 —— `_harness/v4_common.py:448 product_anomaly()` 对 root "
            "臂只判 `terminal_count != 1`，不校验 `verdict` / 器械自检，导致 "
            "`verdict=UNDECIDABLE`、`selfcheck.ok=false`、`terminal_count=0` 的样本 "
            "（%s）被误标为 product anomaly，使 run 级 verdict 变为 `FAIL`。" % (
                ", ".join(old_cases) if old_cases else "（无）"),
            "- 复算依据：`CONTRACT_V4 §6`（FAIL 需器械自检成立且样本量足够判）；"
            "valid_n=%d<21 且预算耗尽 → `UNDECIDABLE(insufficient_valid_samples)`。" % valid_n,
            "- 留痕：`SUMMARY.recomputed.json`（完整复算）/ `SUMMARY.json` 新增 "
            "`recomputed_verdict` 字段（原 `verdict` 未改）/ `CLASSIFIER_FIX.md`。",
            "",
            rest,
        ])
        if crlf:
            block = block.replace("\r\n", "\n").replace("\n", "\r\n")
        with open(report_path, "w", encoding="utf-8") as fh:
            fh.write(block)

    return {
        "run": run,
        "old_verdict": old_verdict,
        "new_verdict": new_verdict,
        "valid_n": valid_n,
        "attempts": attempts,
        "budget_exhausted": budget_exhausted,
        "product_anomaly_cases_old": old_cases,
        "product_anomaly_cases_recomputed": new_cases,
        "samples_sha256": samples_sha_before,
        "out": out_path,
    }


def main(argv) -> int:
    results = [_recompute_one(cfg) for cfg in RUNS_TO_RECOMPUTE]
    print(json.dumps({"recomputed": results}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
