# -*- coding: utf-8 -*-
"""CMP7 independent recompute for R17-RERUN-V4 (V15 root n21 + YIELD3 smoke8).

Read-only. Recomputed directly from samples.jsonl; never reuses runner aggregate.
valid predicate is re-derived from raw fields per CONTRACT_V4 §5 (does NOT trust `valid`).
percentile = nearest-rank (inclusive), rank = ceil(p/100 * n), 1-indexed.
Writes only _cmp7/cmp7_recompute_v15.json.
"""
import json, math, os, sys, glob

ROOT = r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122"
V15 = os.path.join(ROOT, "runs", "R17_ROOT_N21V15")
SMOKE = os.path.join(ROOT, "runs", "R17_YIELD3_SMOKE8")
P5_CANON = {"p50": 207.3, "p95": 258.6, "n": 21,
            "source": r"test_reports/f701a/p5_20261121_final/REPORT.md"}


def load_jsonl(p):
    rows = []
    with open(p, encoding="utf-8") as f:
        for ln in f:
            if ln.strip():
                rows.append(json.loads(ln))
    return rows


def nr(values, p):
    """nearest-rank percentile (inclusive): sorted, rank=ceil(p/100*n), 1-indexed."""
    if not values:
        return None
    s = sorted(values)
    n = len(s)
    rank = max(1, int(math.ceil(p / 100.0 * n)))
    return s[rank - 1]


def stats(values):
    if not values:
        return {"n": 0}
    v = [float(x) for x in values]
    return {
        "n": len(v),
        "p50": round(nr(v, 50), 4),
        "p95": round(nr(v, 95), 4),
        "min": round(min(v), 4),
        "max": round(max(v), 4),
        "mean": round(sum(v) / len(v), 4),
    }


# ---- re-derive validity from raw fields (CONTRACT_V4 §5) ----
def gate5(d):
    """Return (bool, failing_fields). Re-derived, does not trust d['valid']."""
    fails = []
    if d.get("verdict") != "PASS":
        fails.append("verdict!=PASS")
    if d.get("pointer_mode") != "real":
        fails.append("pointer_mode!=real")
    if d.get("dom_click_used") is not False:
        fails.append("dom_click_used!=False")
    tn = d.get("trusted_n")
    if not (isinstance(tn, int) and tn >= 2):
        fails.append("trusted_n<2")
    if d.get("hit_inAnchor") is not True:
        fails.append("inAnchor!=True")
    if d.get("t_stop_from_trusted") is not True:
        fails.append("t_stop_from_trusted!=True")
    if d.get("terminal_count") != 1:
        fails.append("terminal_count!=1")
    if d.get("D_total") is None:
        fails.append("D_total is None")
    mn = d.get("max_node")
    if not (isinstance(mn, (int, float)) and mn >= 10):
        fails.append("max_node<10")
    idm = d.get("identity_ms")
    if not (isinstance(idm, (int, float)) and abs(idm) <= 2):
        fails.append("identity_ms>2 or missing")
    return (len(fails) == 0, fails)


def recompute(batch_dir, name, expected_budget_segments):
    samples = load_jsonl(os.path.join(batch_dir, "samples.jsonl"))
    summary = json.load(open(os.path.join(batch_dir, "SUMMARY.json"), encoding="utf-8"))

    # independent valid derivation: gate5 AND not natural_completion
    gate5_only = []
    valid = []
    for d in samples:
        g, fails = gate5(d)
        if g:
            gate5_only.append(d["case_id"])
        if g and not d.get("natural_completion"):
            valid.append(d)

    # invalid grouping (recompute from raw fields)
    invalid = [d for d in samples if d["case_id"] not in {x["case_id"] for x in valid}]
    by_class = {}
    by_reason = {}
    for d in invalid:
        cls = d.get("invalid_class") or "(none)"
        raw = d.get("invalid_reason") or "(none)"
        by_class[cls] = by_class.get(cls, 0) + 1
        by_reason[raw] = by_reason.get(raw, 0) + 1

    D = [d["D_total"] for d in valid if d.get("D_total") is not None]
    ID = [d["identity_ms"] for d in valid if isinstance(d.get("identity_ms"), (int, float))]
    MN = [d["max_node"] for d in valid if isinstance(d.get("max_node"), (int, float))]
    CS = [d["wall_actual_s"] for d in samples if isinstance(d.get("wall_actual_s"), (int, float))]

    # natural completion bucket
    natural = [d["case_id"] for d in samples if d.get("natural_completion")]

    # real-pointer audit (KPI path = valid set; plus all attempts)
    def pointer_audit(rows):
        n = len(rows)
        return {
            "n": n,
            "pointer_real": sum(1 for d in rows if d.get("pointer_mode") == "real"),
            "trusted_ge2": sum(1 for d in rows if isinstance(d.get("trusted_n"), int) and d.get("trusted_n") >= 2),
            "in_anchor": sum(1 for d in rows if d.get("hit_inAnchor") is True),
            "dom_click_false": sum(1 for d in rows if d.get("dom_click_used") is False),
            "dom_click_true": sum(1 for d in rows if d.get("dom_click_used") is True),
            "pointer_null": sum(1 for d in rows if d.get("pointer_mode") is None),
        }

    valid_all_interrupted = all(
        (d.get("pre_stop_root_terminal_reason") not in ("completed",))
        for d in valid
    ) if valid else None

    # recompute vs summary
    rec = {
        "attempts": len(samples),
        "valid_n": len(valid),
        "invalid_n": len(invalid),
        "valid_n_gate5_only": len(gate5_only),
        "invalid_by_class": dict(sorted(by_class.items())),
        "invalid_raw_by_reason": dict(sorted(by_reason.items())),
        "natural_completion_n": len(natural),
        "natural_completion_cases": natural,
        "D_total_ms": stats(D),
        "identity_ms": stats(ID),
        "identity_scope": sorted({d.get("identity_scope") for d in valid if d.get("identity_scope")}),
        "max_node_ms": stats(MN),
        "case_seconds": stats(CS),
        "tree_short_n": sum(1 for d in samples if d.get("tree_short") is True),
        "real_pointer_all": pointer_audit(samples),
        "real_pointer_valid": pointer_audit(valid),
        "valid_all_interrupted": valid_all_interrupted,
        "valid_case_ids": [d["case_id"] for d in valid],
        "product_anomaly_n": summary.get("product_anomaly_n"),
        "dom_succeeded_vs_interrupted_n": summary.get("dom_succeeded_vs_interrupted_n"),
    }

    # summary side (declared)
    decl = {
        "attempts": summary.get("count_attempted"),
        "valid_n": summary.get("valid_n"),
        "invalid_n": summary.get("invalid_n"),
        "D_total_ms": summary.get("D_total_ms"),
        "identity_ms": summary.get("identity_ms"),
        "identity_scope": summary.get("identity_scope"),
        "max_node_ms": summary.get("max_node_ms"),
        "case_seconds": summary.get("case_seconds"),
        "natural_completion_n": summary.get("natural_completion_n"),
        "tree_short_n": summary.get("tree_short_n"),
        "tree_short_rate": summary.get("tree_short_rate"),
        "invalid_by_class": summary.get("invalid_by_class"),
        "invalid_raw_by_reason": summary.get("invalid_raw_by_reason"),
        "verdict": summary.get("verdict"),
        "verdict_reason": summary.get("verdict_reason"),
        "product_anomaly_n": summary.get("product_anomaly_n"),
        "dom_succeeded_vs_interrupted_n": summary.get("dom_succeeded_vs_interrupted_n"),
    }

    # discrepancies recompute vs declared
    disc = []
    for k in ["attempts", "valid_n", "invalid_n", "natural_completion_n", "tree_short_n"]:
        if rec.get(k) != decl.get(k):
            disc.append(f"{k}: recomputed={rec.get(k)} declared={decl.get(k)}")
    for k in ["D_total_ms", "identity_ms"]:
        r = rec.get(k) or {}
        dcl = decl.get(k) or {}
        for f in ["n", "p50", "p95", "min", "max"]:
            if r.get(f) != dcl.get(f):
                # allow tiny rounding on mean only
                disc.append(f"{k}.{f}: recomputed={r.get(f)} declared={dcl.get(f)}")
    if decl.get("invalid_by_class") and rec["invalid_by_class"] != decl["invalid_by_class"]:
        disc.append("invalid_by_class mismatch")
    if decl.get("invalid_raw_by_reason") and rec["invalid_raw_by_reason"] != decl["invalid_raw_by_reason"]:
        disc.append("invalid_raw_by_reason mismatch")

    return {"name": name, "batch_dir": batch_dir, "declared": decl,
            "recompute": rec, "discrepancies": disc}


def case_id_set(batch_dir):
    p = os.path.join(batch_dir, "samples.jsonl")
    if not os.path.exists(p):
        return None
    return {d["case_id"] for d in load_jsonl(p)}


def main():
    v15 = recompute(V15, "V15_ROOT_N21V15", 8)
    smoke = recompute(SMOKE, "YIELD3_SMOKE8", 2)

    # authenticity: case_id overlap with earlier batches
    v15_ids = case_id_set(V15)
    hist_dirs = {
        "V14": os.path.join(ROOT, "runs", "R17_ROOT_N21V14"),
        "V13": os.path.join(ROOT, "runs", "R17_ROOT_N21V13"),
        "V8": os.path.join(ROOT, "runs", "R17_ROOT_N21V8"),
        "V12": os.path.join(ROOT, "runs", "R17_ROOT_N21V12"),
        "V7": os.path.join(ROOT, "runs", "R17_ROOT_N21V7"),
        "V6": os.path.join(ROOT, "runs", "R17_ROOT_N21V6"),
    }
    overlap = {}
    for k, p in hist_dirs.items():
        s = case_id_set(p)
        if s is None:
            overlap[k] = "missing"
        else:
            inter = v15_ids & s
            overlap[k] = {"n_intersect": len(inter), "examples": sorted(inter)[:3],
                          "hist_n": len(s)}
    # also smoke ids vs V15 (distinct batches)
    smoke_ids = case_id_set(SMOKE)
    overlap_smoke_vs_v15 = len(smoke_ids & v15_ids)

    # ratio (scope only; NOT regression)
    p50 = v15["recompute"]["D_total_ms"].get("p50")
    p95 = v15["recompute"]["D_total_ms"].get("p95")
    ratio = None
    if p50:
        ratio = {
            "root_v15_p50": p50,
            "p5_canon_p50": P5_CANON["p50"],
            "p50_ratio": round(p50 / P5_CANON["p50"], 4),
            "root_v15_p95": p95,
            "p5_canon_p95": P5_CANON["p95"],
            "p95_ratio": round(p95 / P5_CANON["p95"], 4) if p95 else None,
            "both_gt_2x": (p50 / P5_CANON["p50"] > 2.0),
            "note": "scope-only; R17 root-stop != P5 child-stop; NOT a regression (CONTRACT_V4 §1/§3)",
        }

    # yield arithmetic under observed invalid mix
    att = v15["recompute"]["attempts"]
    vn = v15["recompute"]["valid_n"]
    kernel_dead = sum(v for k, v in v15["recompute"]["invalid_by_class"].items() if "kernel_api_200" in k)
    non_kernel_att = att - kernel_dead
    yield_all = vn / att if att else None
    yield_non_kernel = vn / non_kernel_att if non_kernel_att else None
    # ceilings: segments<=8 x cap6 = 48 ; global attempts cap 60
    arith = {
        "attempts_observed": att,
        "valid_n": vn,
        "kernel_dead_n": kernel_dead,
        "kernel_dead_rate": round(kernel_dead / att, 4) if att else None,
        "non_kernel_attempts": non_kernel_att,
        "observed_valid_rate_all": round(yield_all, 4) if yield_all is not None else None,
        "observed_valid_rate_non_kernel": round(yield_non_kernel, 4) if yield_non_kernel is not None else None,
        "attempt_ceiling_segments_x_cap": 48,
        "global_attempts_cap": 60,
        "valid_at_48_all_rate": round(48 * yield_all, 2) if yield_all is not None else None,
        "valid_at_48_non_kernel_rate": round(48 * yield_non_kernel, 2) if yield_non_kernel is not None else None,
        "valid_at_60_all_rate": round(60 * yield_all, 2) if yield_all is not None else None,
        "required_rate_for_21_at_48": round(21 / 48, 4),
        "reachable_21_at_observed_rate": bool(48 * (yield_all or 0) >= 21),
        "reachable_21_if_kernel_stable": bool(48 * (yield_non_kernel or 0) >= 21),
    }

    out = {
        "role": "independent comparison leaf CMP7 (read-only recompute; not executor, not self-review)",
        "generated_at": "2026-11-22 (run day 2026-11-23)",
        "percentile_method": "nearest-rank inclusive (rank=ceil(p/100*n), 1-indexed)",
        "valid_method": "gate5(CONTRACT_V4 §5 fields) AND not natural_completion; re-derived, not trusting d['valid']",
        "v15": v15,
        "smoke": smoke,
        "authenticity": {"v15_case_id_overlap": overlap,
                         "smoke_vs_v15_intersect": overlap_smoke_vs_v15},
        "scope_ratio_vs_p5_canon": ratio,
        "yield_arithmetic": arith,
    }
    outp = os.path.join(ROOT, "_cmp7", "cmp7_recompute_v15.json")
    with open(outp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("WROTE", outp)
    print(json.dumps({"v15_valid": vn, "v15_attempts": att, "smoke_valid": smoke["recompute"]["valid_n"],
                      "v15_D": v15["recompute"]["D_total_ms"], "ratio": ratio,
                      "v15_discrepancies": v15["discrepancies"],
                      "smoke_discrepancies": smoke["discrepancies"],
                      "overlap": overlap, "arith": arith}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
