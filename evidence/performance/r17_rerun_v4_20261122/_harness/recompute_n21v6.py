# -*- coding: utf-8 -*-
"""Independent recompute for batch R17_ROOT_N21V6 (leaf N21-FINAL).

Read-only over runs/R17_ROOT_N21V6/samples.jsonl + segments.jsonl + SUMMARY.json.
Re-derives `valid` from the frozen CONTRACT_V4 §5 definition WITHOUT calling
v4_common.valid() (independent re-implementation), then compares against the stored
flags so a silent drift between runner and contract cannot hide.

Emits runs/R17_ROOT_N21V6/RECOMPUTE_V6.json (no sampling, no stack contact).
"""
from __future__ import annotations

import hashlib
import json
import math
import os

RUN = r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R17_ROOT_N21V6"
SAMPLES = os.path.join(RUN, "samples.jsonl")
SEGMENTS = os.path.join(RUN, "segments.jsonl")
SUMMARY = os.path.join(RUN, "SUMMARY.json")
OUT = os.path.join(RUN, "RECOMPUTE_V6.json")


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


def valid_v6(s):
    """CONTRACT_V4 §5, re-implemented independently (root-stop arm)."""
    reasons = []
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
    if s.get("identity_ms") is None or abs(float(s["identity_ms"])) > 2.0:
        reasons.append("identity>2ms")
    return (not reasons), reasons


def main():
    samples = rows(SAMPLES)
    segments = rows(SEGMENTS)
    summary = json.load(open(SUMMARY, "r", encoding="utf-8"))

    revalid = []
    mismatches = []
    for s in samples:
        ok, why = valid_v6(s)
        revalid.append(ok)
        if bool(s.get("valid")) != ok:
            mismatches.append({"case_id": s.get("case_id"), "stored": s.get("valid"),
                               "recomputed": ok, "why": why})

    valid = [s for s, ok in zip(samples, revalid) if ok]
    invalid = [s for s, ok in zip(samples, revalid) if not ok]

    by_class, raw_by_reason = {}, {}
    for s in invalid:
        c = s.get("invalid_class") or "unclassified"
        by_class[c] = by_class.get(c, 0) + 1
        r = s.get("invalid_reason") or "unknown"
        raw_by_reason[r] = raw_by_reason.get(r, 0) + 1

    no_flip_sub = {}
    for s in invalid:
        if (s.get("invalid_class") == "invalid(dom_flip_missing)"
                or s.get("invalid_reason") == "no_terminal_dom_flip_observed"):
            state = s.get("root_dom_state_at_flip")
            term = s.get("target_terminal_count")
            key = "A_run_not_terminated" if term in (0, None) else "B_projection_not_updated"
            key += "|root_dom_state=%s" % state
            no_flip_sub[key] = no_flip_sub.get(key, 0) + 1

    d_vals = [s.get("D_total") for s in valid]
    i_vals = [s.get("identity_ms") for s in valid]
    m_vals = [s.get("max_node") for s in valid]

    out = {
        "schema": "r17rerunv4.n21v6.recompute.v1",
        "run_dir": RUN,
        "input_sha256": {"samples.jsonl": sha256(SAMPLES),
                         "segments.jsonl": sha256(SEGMENTS),
                         "SUMMARY.json": sha256(SUMMARY)},
        "attempts": len(samples),
        "valid_n_recomputed": len(valid),
        "valid_n_stored": summary.get("valid_n"),
        "valid_flag_mismatches": mismatches,
        "invalid_by_class": by_class,
        "invalid_raw_by_reason": raw_by_reason,
        "dom_flip_missing_subclasses": no_flip_sub,
        "D_total_ms": dist(d_vals),
        "identity_ms": dist(i_vals),
        "max_node_ms": dist(m_vals),
        "D_total_values": sorted(v for v in d_vals if v is not None),
        "identity_scope": sorted({s.get("identity_scope") for s in valid if s.get("identity_scope")}),
        "identity_ok_all": all(s.get("identity_ok") is not False for s in valid),
        "segments": [{"segment": s.get("segment"), "cases": len(s.get("case_ids") or []),
                      "valid": s.get("valid_n"), "stop_reason": s.get("stop_reason"),
                      "restart_used": (s.get("restart") or {}).get("restart_used"),
                      "readiness_ok": (s.get("restart") or {}).get("readiness_ok")}
                     for s in segments],
        "stored_verdict": summary.get("verdict"),
        "stored_verdict_reason": summary.get("verdict_reason"),
        "recomputed_verdict": ("PASS" if len(valid) >= 21
                               else "UNDECIDABLE(insufficient_valid_samples)"),
        "four_value_note": ("budget exhausted (segments=%d, attempts=%d) with valid_n=%d<21"
                            % (len(segments), len(samples), len(valid))),
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"ok": not mismatches, "valid_n": len(valid), "attempts": len(samples),
                      "mismatches": len(mismatches), "out": OUT}, ensure_ascii=True))
    return 0 if not mismatches else 1


if __name__ == "__main__":
    raise SystemExit(main())
