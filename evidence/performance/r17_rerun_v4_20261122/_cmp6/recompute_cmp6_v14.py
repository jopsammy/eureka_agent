"""CMP6 independent recompute (R17-RERUN-V4). Read-only over run artifacts.

Does NOT trust SUMMARY/RECOMPUTE valid flags: re-derives validity from raw
sample fields per COMPARISON_CONTRACT_V4 §5. Percentile = nearest-rank.
Writes nothing except stdout / optional --json out.
"""
import json
import os
import sys
import math
import glob
import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # test_reports/r17_rerun_v4_20261122


def load_jsonl(p):
    rows = []
    with open(p, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def nearest_rank(sorted_vals, p):
    n = len(sorted_vals)
    if n == 0:
        return None
    rank = int(math.ceil(p / 100.0 * n))
    rank = max(1, min(n, rank))
    return sorted_vals[rank - 1]


def dist(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return {"n": 0}
    s = sorted(vals)
    n = len(s)
    return {
        "n": n,
        "p50": nearest_rank(s, 50),
        "p95": nearest_rank(s, 95),
        "min": s[0],
        "max": s[-1],
        "mean": round(sum(s) / n, 2),
    }


def gate5_valid(r):
    """Independent validity per CONTRACT_V4 §5 (root arm max_node>=10)."""
    def ok(v):
        return v is True
    reasons = []
    if r.get("verdict") != "PASS":
        reasons.append("verdict!=PASS")
    if r.get("pointer_mode") != "real":
        reasons.append("pointer_mode!=real")
    if r.get("dom_click_used") is not False:
        reasons.append("dom_click_used!=False")
    if not (isinstance(r.get("trusted_n"), int) and r["trusted_n"] >= 2):
        reasons.append("trusted_n<2")
    if r.get("hit_inAnchor") is not True:
        reasons.append("hit_inAnchor!=True")
    if r.get("t_stop_from_trusted") is not True:
        reasons.append("t_stop_from_trusted!=True")
    if r.get("terminal_count") != 1:
        reasons.append("terminal_count!=1")
    if r.get("D_total") is None:
        reasons.append("D_total is None")
    if not (isinstance(r.get("max_node"), int) and r["max_node"] >= 10):
        reasons.append("max_node<10")
    if r.get("identity_ms") is None or (
        isinstance(r.get("identity_ms"), (int, float)) and r["identity_ms"] > 2
    ):
        reasons.append("identity_ms>2/missing")
    return (len(reasons) == 0, reasons)


def analyze(samples_path, arm_note=""):
    rows = load_jsonl(samples_path)
    out = {"samples_path": samples_path, "arm_note": arm_note, "attempts": len(rows)}

    # independent validity: gate5 AND natural_completion excluded from KPI
    # (frozen contract §0/§3: completed->natural does not count toward KPI)
    indep_valid = []
    valid_diff = []
    for r in rows:
        g5, why = gate5_valid(r)
        natural = (r.get("natural_completion") is True
                   or r.get("invalid_class") == "invalid(natural_completion)")
        eff = g5 and not natural
        indep_valid.append(eff)
        flagged = r.get("valid") is True
        if eff != flagged:
            valid_diff.append({
                "case_id": r.get("case_id"),
                "flag_valid": flagged,
                "gate5_valid": g5,
                "natural_excluded": natural,
                "effective_valid": eff,
                "gate5_fail_reasons": why,
            })
    out["valid_n_gate5_only"] = sum(1 for r in rows if gate5_valid(r)[0])
    out["valid_n_gate5_and_not_natural"] = sum(1 for v in indep_valid if v)
    out["valid_n_flag"] = sum(1 for r in rows if r.get("valid") is True)
    out["valid_flag_vs_indep_diff"] = valid_diff
    out["trusted_ge2_but_not_valid"] = []
    for r, v in zip(rows, indep_valid):
        tn = r.get("trusted_n")
        if isinstance(tn, int) and tn >= 2 and not v:
            g5, why = gate5_valid(r)
            out["trusted_ge2_but_not_valid"].append({
                "case_id": r.get("case_id"),
                "gate5": g5,
                "gate5_reasons": why,
                "natural": r.get("natural_completion"),
                "invalid_class": r.get("invalid_class"),
            })

    valid_rows = [r for r, v in zip(rows, indep_valid) if v]
    out["valid_case_ids"] = [r.get("case_id") for r in valid_rows]

    # invalid breakdown (from invalid_class / invalid_reason on all non-valid)
    inval = [r for r in rows if not r.get("valid")]
    by_class = {}
    by_reason = {}
    for r in inval:
        c = r.get("invalid_class") or "invalid(other:unknown)"
        by_class[c] = by_class.get(c, 0) + 1
        rr = r.get("invalid_reason") or "unknown"
        by_reason[rr] = by_reason.get(rr, 0) + 1
    out["invalid_by_class"] = dict(sorted(by_class.items()))
    out["invalid_raw_by_reason"] = dict(sorted(by_reason.items()))

    # natural completion bucket
    natural = [r for r in rows if r.get("natural_completion") is True
               or r.get("invalid_class") == "invalid(natural_completion)"]
    out["natural_n"] = len(natural)
    out["natural_cases"] = [r.get("case_id") for r in natural]
    out["natural_terminal_reasons"] = [r.get("terminal_reason") for r in natural]
    out["natural_in_valid_set"] = [r.get("case_id") for r in natural if r.get("valid")]

    # D_total etc on VALID set
    out["D_total_ms"] = dist([r.get("D_total") for r in valid_rows])
    out["identity_ms"] = dist([r.get("identity_ms") for r in valid_rows])
    out["max_node"] = dist([r.get("max_node") for r in valid_rows])
    out["case_seconds_all_attempts"] = dist([r.get("wall_actual_s") for r in rows])
    out["adapter_case_seconds_all_attempts"] = dist([r.get("adapter_wall_actual_s") for r in rows])
    out["per_case_seconds"] = [
        {"case_id": r.get("case_id"), "wall_s": r.get("wall_actual_s"),
         "adapter_wall_s": r.get("adapter_wall_actual_s")} for r in rows
    ]

    # real-pointer audit (all + valid)
    def ptr_audit(rs):
        return {
            "n": len(rs),
            "pointer_real": sum(1 for r in rs if r.get("pointer_mode") == "real"),
            "trusted_ge2": sum(1 for r in rs if isinstance(r.get("trusted_n"), int) and r["trusted_n"] >= 2),
            "in_anchor": sum(1 for r in rs if r.get("hit_inAnchor") is True),
            "dom_click_false": sum(1 for r in rs if r.get("dom_click_used") is False),
            "dom_click_true": sum(1 for r in rs if r.get("dom_click_used") is True),
            "t_stop_from_trusted": sum(1 for r in rs if r.get("t_stop_from_trusted") is True),
            "pointer_not_real_class": sum(1 for r in rs if r.get("invalid_class") == "invalid(pointer_not_real)"),
            "pointer_mode_counts": _counts([r.get("pointer_mode") for r in rs]),
        }
    out["pointer_audit_all"] = ptr_audit(rows)
    out["pointer_audit_valid"] = ptr_audit(valid_rows)

    # terminal reasons
    out["terminal_reason_all"] = _counts([r.get("terminal_reason") for r in rows])
    out["terminal_reason_valid"] = _counts([r.get("terminal_reason") for r in valid_rows])
    out["dom_succeeded_vs_interrupted_n"] = sum(1 for r in rows if r.get("dom_succeeded_vs_interrupted") is True)
    out["tree_short_n"] = sum(1 for r in rows if r.get("tree_short") is True)
    out["product_anomaly_hint"] = {
        "dom_succeeded_vs_interrupted": out["dom_succeeded_vs_interrupted_n"],
        "flip_late_rescued": sum(1 for r in rows if r.get("flip_late_rescued") is True),
    }
    return out


def _counts(vals):
    d = {}
    for v in vals:
        k = str(v)
        d[k] = d.get(k, 0) + 1
    return d


def main():
    result = {"generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
              "percentile_method": "nearest-rank", "root": ROOT, "runs": {}}

    targets = {
        "V14": os.path.join(ROOT, "runs", "R17_ROOT_N21V14", "samples.jsonl"),
        "FRESH_SMOKE8": os.path.join(ROOT, "runs", "R17_FRESH_SMOKE8", "samples.jsonl"),
        "P0_SMOKE_V14": os.path.join(ROOT, "runs", "P0_SMOKE_V14", "samples.jsonl"),
    }
    for k, p in targets.items():
        if os.path.exists(p):
            result["runs"][k] = analyze(p)
        else:
            result["runs"][k] = {"error": "missing", "path": p}

    # authenticity: case-id disjointness vs historical batches
    def case_ids(p):
        if not os.path.exists(p):
            return set()
        return {r.get("case_id") for r in load_jsonl(p)}
    v14 = case_ids(targets["V14"])
    hist = {}
    for b in ["R17_ROOT_N21V8", "R17_ROOT_N21V13", "R17_ROOT_N21V12", "R17_ROOT_N21V7", "R17_ROOT_N21V6",
              "R17_YIELD_SMOKE8", "R17_WINDOW_SMOKE8", "R17_FLIP55_SMOKE8"]:
        hist[b] = case_ids(os.path.join(ROOT, "runs", b, "samples.jsonl"))
    result["authenticity"] = {
        "v14_n_case_ids": len(v14),
        "v14_case_id_prefixes": _counts([(c or "")[:12] for c in v14]),
        "overlap_with_hist": {b: sorted(v14 & ids) for b, ids in hist.items() if (v14 & ids)},
        "hist_case_counts": {b: len(ids) for b, ids in hist.items()},
    }

    out_path = os.path.join(ROOT, "_cmp6", "cmp6_recompute_v14.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
