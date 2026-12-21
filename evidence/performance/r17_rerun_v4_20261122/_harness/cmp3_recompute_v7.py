#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CMP3 independent recompute: R17_ROOT_N21V7 (parallel prompt) + R17_PAR_SMOKE8.

Read-only aggregation over already-captured samples.jsonl. Does not sample,
does not start/stop any stack, does not mutate SUMMARY or samples.
Reference contract: COMPARISON_CONTRACT_V4.md §4/§5.
Output: _harness/cmp3_recompute_v7.json
"""
import json, math, os, hashlib, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P5_CANON_REPORT = os.path.join(ROOT, "..", "f701a", "p5_20261121_final", "REPORT.md")


def load_jsonl(path):
    rows = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return rows


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def nearest_rank(values, q):
    """nearest-rank: rank = ceil(q/100 * n), index = rank-1."""
    if not values:
        return None
    v = sorted(values)
    n = len(v)
    rank = max(1, min(n, int(math.ceil(q / 100.0 * n))))
    return v[rank - 1]


def describe(values):
    if not values:
        return {"n": 0, "p50": None, "p95": None, "min": None, "max": None, "mean": None}
    v = sorted(values)
    return {
        "n": len(v),
        "p50": round(nearest_rank(v, 50), 6),
        "p95": round(nearest_rank(v, 95), 6),
        "min": round(v[0], 6),
        "max": round(v[-1], 6),
        "mean": round(sum(v) / len(v), 6),
    }


def audit_valid_contract_v4(s):
    """Independent re-application of CONTRACT_V4 §5 predicate (R17 root arm).

    Returns (predicate_ok, failing_terms). Does NOT overwrite sample.valid.
    """
    fails = []
    if s.get("verdict") != "PASS":
        fails.append("verdict!=PASS")
    if s.get("pointer_mode") != "real":
        fails.append("pointer_mode!=real")
    if s.get("dom_click_used") is not False:
        fails.append("dom_click_used!=False")
    if (s.get("trusted_n") or 0) < 2:
        fails.append("trusted_n<2")
    if s.get("hit_inAnchor") is not True:
        fails.append("hit.inAnchor!=True")
    if s.get("t_stop_from_trusted") is not True:
        fails.append("t_stop_from_trusted!=True")
    if s.get("terminal_count") != 1:
        fails.append("terminal_count!=1")
    if s.get("D_total") is None:
        fails.append("D_total is None")
    if (s.get("max_node") or 0) < 10:
        fails.append("max_node<10")
    if s.get("identity_ms") is None:
        fails.append("identity_ms is None")
    elif abs(s.get("identity_ms")) > 2:
        fails.append("identity_ms>2")
    return (len(fails) == 0, fails)


def recompute(run_dir, expected_valid):
    sp = os.path.join(run_dir, "samples.jsonl")
    samples = load_jsonl(sp)
    attempts = len(samples)

    valid_flag_n = sum(1 for s in samples if s.get("valid") is True)
    pred_ok = [s for s in samples if audit_valid_contract_v4(s)[0]]
    mismatches = []
    for s in samples:
        ok, _ = audit_valid_contract_v4(s)
        if ok != (s.get("valid") is True):
            mismatches.append({"case_id": s.get("case_id"), "sample_valid": s.get("valid"), "predicate_ok": ok})

    valid_samples = [s for s in samples if s.get("valid") is True]

    invalid_by_class = collections.Counter()
    invalid_by_reason = collections.Counter()
    for s in samples:
        if s.get("valid") is True:
            continue
        cls = s.get("invalid_class") or "invalid(<none>)"
        rsn = s.get("invalid_reason") or s.get("reason") or "<none>"
        invalid_by_class[cls] += 1
        invalid_by_reason[rsn] += 1

    d_total = [s["D_total"] for s in valid_samples if s.get("D_total") is not None]
    identity = [s["identity_ms"] for s in valid_samples if s.get("identity_ms") is not None]
    max_node = [s["max_node"] for s in valid_samples if s.get("max_node") is not None]
    max_node_all = collections.Counter(
        (s.get("max_node") if s.get("max_node") is not None else "null") for s in samples
    )

    # real-pointer audit over ALL attempts and over valid (KPI) only
    def ptr_counts(rows):
        return {
            "rows": len(rows),
            "pointer_mode_real": sum(1 for s in rows if s.get("pointer_mode") == "real"),
            "trusted_n_ge2": sum(1 for s in rows if (s.get("trusted_n") or 0) >= 2),
            "inAnchor_true": sum(1 for s in rows if s.get("hit_inAnchor") is True),
            "dom_click_false": sum(1 for s in rows if s.get("dom_click_used") is False),
            "pointer_not_real": sum(1 for s in rows if s.get("pointer_mode") != "real"),
            "pointer_mode_null": sum(1 for s in rows if s.get("pointer_mode") is None),
        }

    t_ui_basis = collections.Counter((s.get("t_ui_basis") or "None") for s in valid_samples)
    root_dom_state_at_flip = collections.Counter(
        (s.get("root_dom_state_at_flip") or "None") for s in samples
    )
    prompt_variant = collections.Counter()
    for s in samples:
        pv = s.get("prompt_variant") or s.get("tree_prompt_variant") or "ABSENT_IN_SAMPLES"
        prompt_variant[pv] += 1

    return {
        "run_dir": os.path.relpath(run_dir, ROOT).replace("\\", "/"),
        "samples_sha256": sha256(sp),
        "attempts": attempts,
        "expected_valid_from_summary": expected_valid,
        "valid_n_sample_flag": valid_flag_n,
        "valid_n_independent_predicate": len(pred_ok),
        "valid_flag_vs_predicate_mismatches": mismatches,
        "invalid_n": attempts - valid_flag_n,
        "invalid_by_class": dict(sorted(invalid_by_class.items())),
        "invalid_raw_by_reason": dict(sorted(invalid_by_reason.items())),
        "D_total_ms": describe(d_total),
        "D_total_values_sorted": sorted(round(x, 4) for x in d_total),
        "identity_ms": describe(identity),
        "identity_scope_values": dict(t_ui_basis),
        "max_node_ms": describe(max_node),
        "max_node_all_attempts_dist": {str(k): v for k, v in sorted(max_node_all.items(), key=lambda kv: str(kv[0]))},
        "real_pointer_all_attempts": ptr_counts(samples),
        "real_pointer_valid_kpi": ptr_counts(valid_samples),
        "prompt_variant_in_samples": dict(prompt_variant),
        "t_ui_basis_valid": dict(t_ui_basis),
        "root_dom_state_at_flip_all": dict(root_dom_state_at_flip),
        "valid_case_ids": [s.get("case_id") for s in valid_samples],
    }


def cdp_summary(run_dir):
    p = os.path.join(run_dir, "cdp_health.jsonl")
    rows = load_jsonl(p)
    pre_fail = 0
    post_read_timeout = 0
    post_not_ok = 0
    recovery_used = 0
    for r in rows:
        pg = r.get("cdp_pre_gate") or {}
        if not pg.get("ok"):
            pre_fail += 1
        pr = r.get("cdp_post_read")
        if isinstance(pr, dict):
            if pr.get("error"):
                post_read_timeout += 1
        elif isinstance(pr, str) and ("Timeout" in pr or "timed out" in pr or "error" in pr.lower()):
            post_read_timeout += 1
        if r.get("cdp_post_ok") is False:
            post_not_ok += 1
        if r.get("cdp_post_recovery") is not None:
            recovery_used += 1
    return {
        "rows": len(rows),
        "cdp_pre_gate_fail": pre_fail,
        "cdp_post_read_with_error": post_read_timeout,
        "cdp_post_ok_false": post_not_ok,
        "post_recovery_invoked": recovery_used,
        "keys_variants": len(set(tuple(sorted(r.keys())) for r in rows)),
    }


def compare_to_summary(recompute_block, summary_path):
    s = json.load(open(summary_path, "r", encoding="utf-8"))
    sd = s.get("D_total_ms", {})
    diffs = []

    def cmp(name, a, b):
        if a != b:
            diffs.append({"field": name, "independent": a, "summary": b})

    cmp("count_attempted", recompute_block["attempts"], s.get("count_attempted"))
    cmp("valid_n", recompute_block["valid_n_sample_flag"], s.get("valid_n"))
    cmp("invalid_n", recompute_block["invalid_n"], s.get("invalid_n"))
    cmp("invalid_by_class", recompute_block["invalid_by_class"], s.get("invalid_by_class"))
    cmp("invalid_raw_by_reason", recompute_block["invalid_raw_by_reason"], s.get("invalid_raw_by_reason"))
    for k in ("n", "p50", "p95", "min", "max"):
        cmp("D_total_ms." + k, recompute_block["D_total_ms"][k], sd.get(k))
    # mean: allow rounding-only difference
    a_mean = recompute_block["D_total_ms"].get("mean")
    b_mean = sd.get("mean")
    mean_note = None
    if a_mean is not None and b_mean is not None and round(a_mean, 3) != round(b_mean, 3):
        diffs.append({"field": "D_total_ms.mean", "independent": a_mean, "summary": b_mean})
        mean_note = "NOT rounding-only"
    return {
        "summary_verdict": s.get("verdict"),
        "summary_stop": s.get("stop"),
        "summary_segments_n": s.get("segments_n"),
        "summary_product_anomaly_n": s.get("product_anomaly_n"),
        "summary_resources": s.get("resources"),
        "summary_budget": s.get("budget"),
        "summary_identity_scope": s.get("identity_scope"),
        "diffs": diffs,
        "mean_difference": mean_note or ("rounding-only" if a_mean != b_mean else "none"),
        "mean_independent_exact": a_mean,
        "mean_summary": b_mean,
    }


def ratios(root_stats, child_stats):
    out = {}
    for k in ("p50", "p95", "min", "max", "mean"):
        rv = root_stats.get(k)
        cv = child_stats.get(k)
        if rv is not None and cv:
            out["ratio_" + k] = round(rv / cv, 4)
    return out


def main():
    v7_dir = os.path.join(ROOT, "runs", "R17_ROOT_N21V7")
    sm_dir = os.path.join(ROOT, "runs", "R17_PAR_SMOKE8")
    v6_dir = os.path.join(ROOT, "runs", "R17_ROOT_N21V6")

    v7 = recompute(v7_dir, 6)
    sm = recompute(sm_dir, 6)
    v7["vs_summary"] = compare_to_summary(v7, os.path.join(v7_dir, "SUMMARY.json"))
    sm["vs_summary"] = compare_to_summary(sm, os.path.join(sm_dir, "SUMMARY.json"))
    v7["cdp_health"] = cdp_summary(v7_dir)
    sm["cdp_health"] = cdp_summary(sm_dir)

    # V6 reference for methodology isolation only (not merged)
    v6 = recompute(v6_dir, 13)
    v6["cdp_health"] = cdp_summary(v6_dir)

    # P5 canonical reference stats (from canonical report, cited not recomputed from its samples)
    p5_canon = {"n": 21, "p50": 207.3, "p95": 258.6, "min": 156.6, "max": 488.3, "mean": 218.1952}

    result = {
        "schema": "cmp3_recompute_v7.v1",
        "role": "CMP3 independent comparison leaf (read-only; no sampling; no stack start/stop)",
        "contract": "COMPARISON_CONTRACT_V4.md §4/§5/§6",
        "percentile_method": "nearest-rank (rank=ceil(q/100*n), index=rank-1)",
        "generated_at_utc": __import__("datetime").datetime.utcnow().isoformat() + "Z",
        "write_surface": "test_reports/r17_rerun_v4_20261122/**",
        "v7_root_n21_parallel_prompt": v7,
        "smoke8_parallel_prompt": sm,
        "v6_root_n21_sequential_prompt_reference_only": {
            "note": "methodology/instrument reference only; oracle v4b same, tree prompt DIFFERENT (V6 sequential). Do NOT merge with V7.",
            "attempts": v6["attempts"],
            "valid_n": v6["valid_n_sample_flag"],
            "D_total_ms": v6["D_total_ms"],
            "prompt_variant_in_samples": v6["prompt_variant_in_samples"],
            "invalid_by_class": v6["invalid_by_class"],
        },
        "p5_canon_child_stop_reference": p5_canon,
        "root_child_ratios": {
            "v7_vs_p5_canon": ratios(v7["D_total_ms"], p5_canon),
            "smoke8_vs_p5_canon": ratios(sm["D_total_ms"], p5_canon),
        },
    }

    out = os.path.join(ROOT, "_harness", "cmp3_recompute_v7.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("WROTE", out)


if __name__ == "__main__":
    main()
