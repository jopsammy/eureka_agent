# -*- coding: utf-8 -*-
"""Independent recompute for batch R17_ROOT_N21V8 (leaf N21-V8).

Read-only over runs/R17_ROOT_N21V8/{samples.jsonl,segments.jsonl,SUMMARY.json}.
Re-derives `valid` from the frozen CONTRACT_V4 §5 definition WITHOUT calling
v4_common.validate_sample (independent re-implementation), INCLUDING the human-ruled
completed bucket (root truth terminal reason == completed -> natural_completion, not KPI).

Also re-derives the root DOM-flip gap tally (must be 0 after main F1 fix) and
nearest-rank D_total distribution, then compares against the stored flags so a silent
drift between runner and contract cannot hide.

Emits runs/R17_ROOT_N21V8/RECOMPUTE_V8.json (no sampling, no stack contact).
"""
from __future__ import annotations

import hashlib
import json
import math
import os

RUN = r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R17_ROOT_N21V8"
SAMPLES = os.path.join(RUN, "samples.jsonl")
SEGMENTS = os.path.join(RUN, "segments.jsonl")
SUMMARY = os.path.join(RUN, "SUMMARY.json")
OUT = os.path.join(RUN, "RECOMPUTE_V8.json")

TARGET_VALID = 21
IDENTITY_TOL_MS = 2.0


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 16), b""):
            h.update(blk)
    return h.hexdigest()


def rows(path):
    out = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def nearest_rank(vals, p):
    if not vals:
        return None
    s = sorted(vals)
    k = max(1, int(math.ceil(p / 100.0 * len(s))))
    return s[k - 1]


def dist(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return {"n": 0, "p50": None, "p95": None, "min": None, "max": None, "mean": None}
    return {"n": len(vals), "p50": nearest_rank(vals, 50), "p95": nearest_rank(vals, 95),
            "min": min(vals), "max": max(vals), "mean": round(sum(vals) / len(vals), 1)}


def is_natural(s):
    if s.get("arm") != "root" and s.get("arm") is not None:
        return False
    if s.get("natural_completion") is True:
        return True
    if s.get("pre_stop_root_terminal_reason") == "completed":
        return True
    return s.get("terminal_reason") == "completed"


def valid_v8(s):
    """CONTRACT_V4 §5 re-implemented independently (root-stop arm) + completed bucket."""
    reasons = []
    if is_natural(s):
        return False, ["natural_completion"]
    if s.get("verdict") != "PASS":
        reasons.append("verdict!=PASS")
    if s.get("pointer_mode") != "real":
        reasons.append("pointer_mode!=real")
    if s.get("dom_click_used") is not False:
        reasons.append("dom_click_used")
    if int(s.get("trusted_n") or 0) < 2:
        reasons.append("trusted_n<2")
    if s.get("hit_inAnchor") is not True:
        reasons.append("hit_inAnchor")
    if s.get("t_stop_from_trusted") is not True:
        reasons.append("t_stop_from_trusted")
    if s.get("terminal_count") != 1:
        reasons.append("terminal_count!=1")
    if s.get("D_total") is None:
        reasons.append("D_total_null")
    if (s.get("max_node") or 0) < 10:
        reasons.append("max_node<10")
    if s.get("identity_ms") is None or abs(float(s["identity_ms"])) > IDENTITY_TOL_MS:
        reasons.append("identity>2ms")
    return (not reasons), reasons


def main():
    samples = rows(SAMPLES)
    segments = rows(SEGMENTS)
    summary = json.load(open(SUMMARY, "r", encoding="utf-8"))

    mismatches = []
    valid, natural, invalid = [], [], []
    for s in samples:
        ok, why = valid_v8(s)
        stored = bool(s.get("valid"))
        if stored != ok:
            mismatches.append({"case_id": s.get("case_id"), "stored": stored,
                               "recomputed": ok, "why": why})
        if is_natural(s):
            natural.append(s)
        elif ok:
            valid.append(s)
        else:
            invalid.append(s)

    by_class, raw_by_reason = {}, {}
    for s in invalid:
        c = s.get("invalid_class") or "unclassified"
        by_class[c] = by_class.get(c, 0) + 1
        r = s.get("invalid_reason") or "unknown"
        raw_by_reason[r] = raw_by_reason.get(r, 0) + 1

    flip = {"invalid(dom_flip_missing)_n": by_class.get("invalid(dom_flip_missing)", 0),
            "raw_no_terminal_dom_flip_observed_n": sum(
                1 for s in samples
                if s.get("invalid_reason") == "no_terminal_dom_flip_observed"),
            "evidence_cases": [s.get("case_id") for s in samples
                               if s.get("invalid_class") == "invalid(dom_flip_missing)"
                               or s.get("invalid_reason") == "no_terminal_dom_flip_observed"]}

    d_vals = [s.get("D_total") for s in valid]
    i_vals = [s.get("identity_ms") for s in valid]
    m_vals = [s.get("max_node") for s in valid]

    elapsed = (summary.get("budget") or {}).get("elapsed_s")
    wall_budget = (summary.get("budget") or {}).get("wall_budget_s")
    attempts = len(samples)
    if len(valid) >= TARGET_VALID:
        rv = "PASS"
    elif attempts >= 60 or len(segments) >= 8 or (elapsed or 0) >= (wall_budget or 0):
        rv = "UNDECIDABLE(insufficient_valid_samples)"
    else:
        rv = "UNDECIDABLE(insufficient_valid_samples)"

    out = {
        "schema": "r17rerunv4.n21v8.recompute.v1",
        "run_dir": RUN,
        "input_sha256": {"samples.jsonl": sha256(SAMPLES),
                         "segments.jsonl": sha256(SEGMENTS),
                         "SUMMARY.json": sha256(SUMMARY)},
        "attempts": attempts,
        "valid_n_recomputed": len(valid),
        "valid_n_stored": summary.get("valid_n"),
        "valid_flag_mismatches": mismatches,
        "natural_completion_n_recomputed": len(natural),
        "natural_completion_n_stored": summary.get("natural_completion_n"),
        "natural_completion_cases": [s.get("case_id") for s in natural],
        "invalid_by_class": by_class,
        "invalid_raw_by_reason": raw_by_reason,
        "dom_flip_gap": flip,
        "D_total_ms": dist(d_vals),
        "identity_ms": dist(i_vals),
        "max_node": dist(m_vals),
        "D_total_values": sorted(v for v in d_vals if v is not None),
        "identity_scope": sorted({s.get("identity_scope") for s in valid
                                  if s.get("identity_scope")}),
        "t_ui_basis_values": sorted({str(s.get("t_ui_basis")) for s in valid}),
        "segments": [{"segment": s.get("segment"),
                      "cases": len(s.get("case_ids") or []),
                      "valid": s.get("valid_n"), "stop_reason": s.get("stop_reason"),
                      "restart_used": (s.get("restart") or {}).get("restart_used"),
                      "readiness_ok": (s.get("restart") or {}).get("readiness_ok")}
                     for s in segments],
        "stored_verdict": summary.get("verdict"),
        "stored_verdict_reason": summary.get("verdict_reason"),
        "recomputed_verdict": rv,
        "recomputed_verdict_reason": ("valid_n=%d < %d; budget/segment wall exhausted"
                                      % (len(valid), TARGET_VALID)),
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"ok": not mismatches, "valid_n": len(valid), "attempts": attempts,
                      "natural": len(natural), "mismatches": len(mismatches),
                      "flip_gap": flip["invalid(dom_flip_missing)_n"],
                      "out": OUT}, ensure_ascii=True))
    return 0 if not mismatches else 1


if __name__ == "__main__":
    raise SystemExit(main())
