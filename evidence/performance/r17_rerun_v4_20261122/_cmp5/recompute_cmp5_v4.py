"""CMP5 independent recompute (R17-RERUN-V4) - extended.

Read-only over run artifacts; writes only into test_reports/r17_rerun_v4_20261122/_cmp5/.
Does NOT reuse the runner's own recompute script. Frozen VALID predicate per
COMPARISON_CONTRACT_V4 §5 is re-implemented here from raw sample fields; the
completed->natural_completion exclusion (contract header / V8 human ruling) is applied
as an explicitly separate conjunct so the gap in §5 is visible.
"""
import json
import math
import os
import statistics

BASE = r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122"
RUNS = os.path.join(BASE, "runs")
CTL = os.path.join(RUNS, "_FLIP55_CTL")

P5_CANON = {"n": 21, "p50": 207.3, "p95": 258.6, "min": 156.6, "max": 488.3}


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def nearest_rank(values, pct):
    if not values:
        return None
    s = sorted(values)
    k = max(1, math.ceil(pct / 100.0 * len(s)))
    return s[k - 1]


def stats(values):
    values = [v for v in values if v is not None]
    if not values:
        return {"n": 0}
    return {
        "n": len(values),
        "p50": round(nearest_rank(values, 50), 1),
        "p95": round(nearest_rank(values, 95), 1),
        "min": round(min(values), 1),
        "max": round(max(values), 1),
        "mean": round(statistics.fmean(values), 1),
    }


def contract5(s):
    return (
        s.get("verdict") == "PASS"
        and s.get("pointer_mode") == "real"
        and s.get("dom_click_used") is False
        and (s.get("trusted_n") or 0) >= 2
        and s.get("hit_inAnchor") is True
        and s.get("t_stop_from_trusted") is True
        and s.get("terminal_count") == 1
        and s.get("D_total") is not None
        and (s.get("max_node") or 0) >= 10
        and s.get("identity_ms") is not None
        and s.get("identity_ms") <= 2
    )


def kpi_valid(s):
    return contract5(s) and s.get("natural_completion") is not True


def recompute(batch, samples_path):
    rows = load_jsonl(samples_path)
    strict = [r for r in rows if contract5(r)]
    kpi = [r for r in rows if kpi_valid(r)]

    reasons, classes = {}, {}
    for r in rows:
        if kpi_valid(r):
            continue
        reasons[str(r.get("invalid_reason"))] = reasons.get(str(r.get("invalid_reason")), 0) + 1
        classes[str(r.get("invalid_class"))] = classes.get(str(r.get("invalid_class")), 0) + 1

    natural_rows = [r for r in rows if r.get("natural_completion") is True]

    def pack(rs):
        return {
            "n": len(rs),
            "cases": [r["case_id"] for r in rs],
            "D_total_ms": stats([r.get("D_total") for r in rs]),
            "identity_ms": stats([r.get("identity_ms") for r in rs]),
            "max_node": stats([float(r["max_node"]) for r in rs if r.get("max_node") is not None]),
        }

    D = [r.get("D_total") for r in kpi]
    ident_max = None
    if D:
        ident_max = max(
            abs((r["D_total"]) - ((r.get("t_ui") or 0) - (r.get("t_stop") or 0))) for r in kpi
        )

    measured = [r.get("wall_actual_s") for r in rows
                if r.get("wall_actual_s") is not None and r.get("invalid_reason") != "stop_pilot_json_missing"]
    all_wall = [r.get("wall_actual_s") for r in rows if r.get("wall_actual_s") is not None]

    # pointer audit
    def ptr_audit(rs):
        return {
            "n_rows": len(rs),
            "pointer_mode_real": sum(1 for r in rs if r.get("pointer_mode") == "real"),
            "trusted_n_ge2": sum(1 for r in rs if (r.get("trusted_n") or 0) >= 2),
            "inAnchor_true": sum(1 for r in rs if r.get("hit_inAnchor") is True),
            "dom_click_false": sum(1 for r in rs if r.get("dom_click_used") is False),
            "pointer_not_real": sum(1 for r in rs if r.get("pointer_mode") not in (None, "real")),
            "pointer_mode_null": sum(1 for r in rs if r.get("pointer_mode") is None),
            "dom_click_true_cases": [r["case_id"] for r in rs if r.get("dom_click_used") is True],
        }

    flip_rows = [r for r in rows if r.get("flip_wait_ms") is not None]

    return {
        "batch": batch,
        "samples_file": samples_path,
        "attempts": len(rows),
        "valid_n_kpi": len(kpi),
        "valid_n_strict_contract5_only": len(strict),
        "contract5_minus_kpi": [r["case_id"] for r in strict if r not in kpi],
        "invalid_by_reason_excl_natural": reasons,
        "invalid_by_class_excl_natural": classes,
        "natural_completion_n": len(natural_rows),
        "natural_completion_cases": [r["case_id"] for r in natural_rows],
        "natural_completion_terminal_reasons": sorted({str(r.get("terminal_reason")) for r in natural_rows}),
        "natural_completion_all_completed": all(r.get("terminal_reason") == "completed" for r in natural_rows),
        "natural_completion_all_excluded_from_kpi": all(r.get("valid") is False for r in natural_rows),
        "succeeded_without_stop_among_kpi": [
            r["case_id"] for r in kpi if r.get("terminal_reason") in ("succeeded", "completed")
        ],
        "kpi": pack(kpi),
        "identity_invariant_max_abs_ms": ident_max,
        "identity_scope_note": "identity_ms is |D_total-(t_ui-t_stop)| = instrument consistency, trivially 0",
        "case_seconds_measured": stats(measured),
        "case_seconds_all_attempts": stats(all_wall),
        "flip_wait_ms": stats([r.get("flip_wait_ms") for r in flip_rows]),
        "flip_late_rescued_n": sum(1 for r in rows if r.get("flip_late_rescued") is True),
        "flip_late_rescued_cases": [r["case_id"] for r in rows if r.get("flip_late_rescued") is True],
        "dom_succeeded_vs_interrupted_n": sum(1 for r in rows if r.get("dom_succeeded_vs_interrupted") is True),
        "dom_succeeded_vs_interrupted_cases": [r["case_id"] for r in rows if r.get("dom_succeeded_vs_interrupted") is True],
        "late_gt41": [
            {"case_id": r["case_id"], "flip_wait_ms": r.get("flip_wait_ms"),
             "valid": r.get("valid"), "invalid_reason": r.get("invalid_reason"),
             "late_rescued": r.get("flip_late_rescued")}
            for r in rows if r.get("flip_wait_ms") is not None and r.get("flip_wait_ms") > 41000
        ],
        "pointer_audit_all": ptr_audit(rows),
        "pointer_audit_kpi": ptr_audit(kpi),
        "kpi_rows": [
            {"case_id": r["case_id"], "segment": r.get("segment"), "D_total": r.get("D_total"),
             "identity_ms": r.get("identity_ms"), "max_node": r.get("max_node"),
             "terminal_reason": r.get("terminal_reason"), "wall_actual_s": r.get("wall_actual_s")}
            for r in kpi
        ],
        "all_rows": [
            {"case_id": r["case_id"], "segment": r.get("segment"), "verdict": r.get("verdict"),
             "valid": r.get("valid"), "invalid_reason": r.get("invalid_reason"),
             "D_total": r.get("D_total"), "natural_completion": r.get("natural_completion"),
             "terminal_reason": r.get("terminal_reason"), "wall_actual_s": r.get("wall_actual_s"),
             "flip_wait_ms": r.get("flip_wait_ms"), "flip_late_rescued": r.get("flip_late_rescued"),
             "dom_succeeded_vs_interrupted": r.get("dom_succeeded_vs_interrupted")}
            for r in rows
        ],
    }


def resource_check(label):
    path = os.path.join(CTL, "resource-%s.jsonl" % label)
    sup_path = os.path.join(CTL, "supervision-%s.json" % label)
    out = {"label": label, "resource_file": path, "supervision_file": sup_path}
    if os.path.exists(path):
        rows = load_jsonl(path)
        avails = [r["avail_mb"] for r in rows if r.get("avail_mb") is not None]
        lows = [r for r in rows if (r.get("avail_mb") or 1e9) < 6144]
        out.update({
            "samples": len(rows),
            "min_avail_mb": min(avails),
            "max_avail_mb": max(avails),
            "sub6144_n": len(lows),
            "sub6144_samples": [{"t": r.get("t"), "avail_mb": r.get("avail_mb"), "cpu_pct": r.get("cpu_pct")} for r in lows],
            "last_avail_before_end": avails[-3:],
            "sustained_sub6144": len(lows) >= 2,
        })
    if os.path.exists(sup_path):
        sup = json.load(open(sup_path, encoding="utf-8"))
        out["supervision"] = {
            "exit": sup.get("exit"),
            "breach": sup.get("breach"),
            "resources": sup.get("resources"),
            "wall_s": sup.get("wall_s"),
            "deadline_s": sup.get("args", {}).get("deadline_s"),
            "supervision_verdict": sup.get("supervision_verdict"),
            "runner_rc": sup.get("runner_rc"),
            "kill": sup.get("kill"),
            "polls": sup.get("polls"),
            "guard": sup.get("guard"),
        }
    return out


def main():
    targets = {
        "R17_ROOT_N21V12": os.path.join(RUNS, "R17_ROOT_N21V12", "samples.jsonl"),
        "R17_ROOT_N21V13": os.path.join(RUNS, "R17_ROOT_N21V13", "samples.jsonl"),
        "R17_FLIP55_SMOKE8": os.path.join(RUNS, "R17_FLIP55_SMOKE8", "samples.jsonl"),
    }
    res = {k: recompute(k, v) for k, v in targets.items()}

    # ratios vs P5 canonical (scope only; cross-target -> not regression)
    for k in ("R17_ROOT_N21V13", "R17_FLIP55_SMOKE8", "R17_ROOT_N21V12"):
        d = res[k]["kpi"]["D_total_ms"]
        if d.get("n"):
            res[k]["ratio_vs_p5_canon"] = {
                "p50": round(d["p50"] / P5_CANON["p50"], 4),
                "p95": round(d["p95"] / P5_CANON["p95"], 4),
                "min": round(d["min"] / P5_CANON["min"], 4),
                "max": round(d["max"] / P5_CANON["max"], 4),
                "mean": round(d["mean"] / ((P5_CANON["p50"] + P5_CANON["p95"]) / 2), 4),
                "p5_canon": P5_CANON,
                "interpretation": ">2x expected scope (root vs child); not a regression",
            }

    res["resource_verification"] = {
        "R17_ROOT_N21V12": resource_check("n21v12"),
        "R17_FLIP55_SMOKE8": resource_check("smoke8H"),
        "R17_ROOT_N21V13": {
            "resource_file": os.path.join(RUNS, "R17_ROOT_N21V13", "resource-V13.jsonl"),
            "entries": len(load_jsonl(os.path.join(RUNS, "R17_ROOT_N21V13", "resource-V13.jsonl"))),
            "note": "V13 self-stopped at its own pre-case gate; see SUMMARY.segments[*].resource_gate",
        },
    }

    v13_sum = json.load(open(os.path.join(RUNS, "R17_ROOT_N21V13", "SUMMARY.json"), encoding="utf-8"))
    v12_sum = json.load(open(os.path.join(RUNS, "R17_ROOT_N21V12", "SUMMARY.json"), encoding="utf-8"))
    s8_sum = json.load(open(os.path.join(RUNS, "R17_FLIP55_SMOKE8", "SUMMARY.json"), encoding="utf-8"))
    res["declared_vs_recomputed"] = {
        "R17_ROOT_N21V13": {
            "declared": {"attempts": v13_sum["count_attempted"], "valid_n": v13_sum["valid_n"],
                         "natural": v13_sum["natural_completion_n"], "verdict": v13_sum["verdict"],
                         "D_total_ms": v13_sum["D_total_ms"], "identity_ms": v13_sum["identity_ms"],
                         "max_node_ms": v13_sum["max_node_ms"], "case_seconds": v13_sum["case_seconds"],
                         "budget": v13_sum["budget"]},
            "recomputed": {"attempts": res["R17_ROOT_N21V13"]["attempts"],
                           "valid_n": res["R17_ROOT_N21V13"]["valid_n_kpi"],
                           "natural": res["R17_ROOT_N21V13"]["natural_completion_n"],
                           "D_total_ms": res["R17_ROOT_N21V13"]["kpi"]["D_total_ms"],
                           "identity_ms": res["R17_ROOT_N21V13"]["kpi"]["identity_ms"],
                           "max_node": res["R17_ROOT_N21V13"]["kpi"]["max_node"],
                           "case_seconds": res["R17_ROOT_N21V13"]["case_seconds_measured"]},
        },
        "R17_FLIP55_SMOKE8": {
            "declared": {"attempts": s8_sum["count_attempted"], "valid_n": s8_sum["valid_n"],
                         "natural": s8_sum["natural_completion_n"], "verdict": s8_sum["verdict"],
                         "D_total_ms": s8_sum["D_total_ms"], "identity_ms": s8_sum["identity_ms"],
                         "max_node_ms": s8_sum["max_node_ms"], "case_seconds": s8_sum["case_seconds"],
                         "budget": s8_sum["budget"]},
            "recomputed": {"attempts": res["R17_FLIP55_SMOKE8"]["attempts"],
                           "valid_n": res["R17_FLIP55_SMOKE8"]["valid_n_kpi"],
                           "natural": res["R17_FLIP55_SMOKE8"]["natural_completion_n"],
                           "D_total_ms": res["R17_FLIP55_SMOKE8"]["kpi"]["D_total_ms"],
                           "identity_ms": res["R17_FLIP55_SMOKE8"]["kpi"]["identity_ms"],
                           "max_node": res["R17_FLIP55_SMOKE8"]["kpi"]["max_node"],
                           "case_seconds": res["R17_FLIP55_SMOKE8"]["case_seconds_measured"]},
        },
        "R17_ROOT_N21V12": {
            "declared": {"attempts": v12_sum["count_attempted"], "valid_n": v12_sum["valid_n"],
                         "natural": v12_sum["natural_completion_n"], "verdict": v12_sum["verdict"],
                         "D_total_ms": v12_sum["D_total_ms"], "budget": v12_sum["budget"]},
            "recomputed": {"attempts": res["R17_ROOT_N21V12"]["attempts"],
                           "valid_n": res["R17_ROOT_N21V12"]["valid_n_kpi"],
                           "natural": res["R17_ROOT_N21V12"]["natural_completion_n"],
                           "D_total_ms": res["R17_ROOT_N21V12"]["kpi"]["D_total_ms"]},
        },
    }

    out_path = os.path.join(BASE, "_cmp5", "cmp5_recompute_v4.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print("wrote", out_path)


if __name__ == "__main__":
    main()
