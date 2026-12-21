# -*- coding: utf-8 -*-
"""R15.5c red-first bundle (counterfactual RED + positive GREEN). PURE PYTHON.

No product / live / filesystem side effects except writing _harness/redfirst.json when
run as __main__. Every judge used to turn a live D_DOM sample into a verdict must be shown
able to FAIL (RED = deliberately wrong expectation raises AssertionError) and to PASS (GREEN).

Frozen criterion (CONTRACT.md §2/§3):
  A_clean : D_DOM p50 in [36, 100]  -> CONTAMINATION_OR_INSTRUMENT (no product change)
            D_DOM p50 >= 300        -> PRODUCT_PATH
            (100, 300)              -> UNDECIDABLE_AMBIGUOUS_BAND (never coerced)
            n < MIN_N (5)           -> UNDECIDABLE(n_lt_5)
  B_storm : D_DOM p50 >= 300        -> STORM_REPRODUCED
            < 100                   -> NOT_REPRODUCED
            [100, 300)              -> PARTIAL_STORM

Contract for missing marks: D_DOM with a missing face MUST be value=None + null_reason;
a fabricated 0 is a defect (fail-open) and is rejected here.
"""
from __future__ import annotations

import json
import os
import pathlib

MIN_N = 5
CLEAN_LOW = 36.0
CLEAN_HIGH = 100.0
PRODUCT_MIN = 300.0
HERE = pathlib.Path(__file__).resolve().parent


def percentile(values, q):
    vs = sorted(float(v) for v in values
                if isinstance(v, (int, float)) and not isinstance(v, bool))
    if not vs:
        return None
    if len(vs) == 1:
        return vs[0]
    k = (len(vs) - 1) * (float(q) / 100.0)
    lo = int(k)
    hi = min(lo + 1, len(vs) - 1)
    frac = k - lo
    return vs[lo] + (vs[hi] - vs[lo]) * frac


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def metric_cell(a, b, an, bn):
    """Same semantics as probe_r166._metric: missing face -> None + null_reason, never 0."""
    a, b = _num(a), _num(b)
    if a is None or b is None:
        reasons = []
        if a is None:
            reasons.append("missing_" + an)
        if b is None:
            reasons.append("missing_" + bn)
        return {"value": None, "null_reason": "+".join(reasons)}
    return {"value": round(a - b, 1), "null_reason": None}


def extract_ddom(metrics):
    """Read D_DOM from a seven-cell map WITHOUT inventing a value."""
    cell = (metrics or {}).get("D_DOM")
    if isinstance(cell, dict):
        return {"value": _num(cell.get("value")),
                "null_reason": cell.get("null_reason")}
    return {"value": _num(cell),
            "null_reason": None if _num(cell) is not None else "missing_cell"}


def judge_clean(p50):
    v = _num(p50)
    if v is None:
        return {"verdict": "UNDECIDABLE", "reason": "no_value", "p50": None}
    if v >= PRODUCT_MIN:
        return {"verdict": "PRODUCT_PATH", "reason": "p50_ge_%g" % PRODUCT_MIN, "p50": v}
    if CLEAN_LOW <= v <= CLEAN_HIGH:
        return {"verdict": "CONTAMINATION_OR_INSTRUMENT",
                "reason": "p50_in_[%g,%g]" % (CLEAN_LOW, CLEAN_HIGH), "p50": v}
    return {"verdict": "UNDECIDABLE_AMBIGUOUS_BAND",
            "reason": "p50_outside_clean_band_and_below_product", "p50": v}


def judge_storm(p50):
    v = _num(p50)
    if v is None:
        return {"verdict": "UNDECIDABLE", "reason": "no_value", "p50": None}
    if v >= PRODUCT_MIN:
        return {"verdict": "STORM_REPRODUCED", "reason": "p50_ge_%g" % PRODUCT_MIN, "p50": v}
    if v < CLEAN_HIGH:
        return {"verdict": "NOT_REPRODUCED", "reason": "p50_lt_%g" % CLEAN_HIGH, "p50": v}
    return {"verdict": "PARTIAL_STORM", "reason": "p50_in_partial_band", "p50": v}


def judge_arm(arm, ddom_values):
    vals = [v for v in (_num(x) for x in (ddom_values or [])) if v is not None]
    out = {"arm": arm, "n": len(vals),
           "p50": percentile(vals, 50), "p95": percentile(vals, 95),
           "max": max(vals) if vals else None, "values": vals}
    if len(vals) < MIN_N:
        out.update(verdict="UNDECIDABLE", reason="n_lt_%d" % MIN_N)
        return out
    judged = judge_clean(out["p50"]) if arm == "clean" else judge_storm(out["p50"])
    out.update(judged)
    return out


def _must_raise(name, fn):
    try:
        fn()
    except AssertionError as exc:
        return {"name": name, "red": True, "assertion": str(exc)[:200]}
    return {"name": name, "red": False, "error": "no AssertionError"}


def _must_pass(name, fn):
    try:
        fn()
    except AssertionError as exc:
        return {"name": name, "green": False, "error": str(exc)[:200]}
    return {"name": name, "green": True}


def run_all():
    out = {"ok": False, "red": [], "green": [], "thresholds": {
        "min_n": MIN_N, "clean_band": [CLEAN_LOW, CLEAN_HIGH],
        "product_min": PRODUCT_MIN}}

    # ---- RED: clean counterfactual ("360 would still be contamination") must FAIL.
    def _red_clean():
        assert judge_clean(360.0)["verdict"] == "CONTAMINATION_OR_INSTRUMENT", \
            "clean p50=360 must NOT be contamination"
    out["red"].append(_must_raise("clean_red_360_is_not_contamination", _red_clean))

    # ---- RED: storm counterfactual ("50 would still reproduce the storm") must FAIL.
    def _red_storm():
        assert judge_storm(50.0)["verdict"] == "STORM_REPRODUCED", \
            "storm p50=50 must NOT be storm_reproduced"
    out["red"].append(_must_raise("storm_red_50_is_not_storm", _red_storm))

    # ---- RED: missing marks must never be coerced to 0.
    def _red_missing_zero():
        assert extract_ddom({"D_DOM": {"value": None,
                                       "null_reason": "missing_t_commit"}})["value"] == 0, \
            "missing D_DOM must not read as 0"
    out["red"].append(_must_raise("ddom_red_missing_not_zero", _red_missing_zero))

    def _red_cell_zero():
        assert metric_cell(None, 123.0, "t_ui", "t_commit")["value"] == 0, \
            "metric_cell(missing t_ui) must not read as 0"
    out["red"].append(_must_raise("metric_red_missing_not_zero", _red_cell_zero))

    # ---- RED: n<5 must be UNDECIDABLE, not a band verdict.
    def _red_small_n():
        assert judge_arm("clean", [50.0] * (MIN_N - 1))["verdict"] != "UNDECIDABLE", \
            "n<%d must be UNDECIDABLE" % MIN_N
    out["red"].append(_must_raise("clean_red_small_n_undecidable", _red_small_n))

    # ---- GREEN: the frozen verdicts.
    def _green_clean():
        got = judge_clean(50.0)
        assert got["verdict"] == "CONTAMINATION_OR_INSTRUMENT", got
    out["green"].append(_must_pass("clean_green_50_contamination", _green_clean))

    def _green_storm():
        got = judge_storm(360.0)
        assert got["verdict"] == "STORM_REPRODUCED", got
    out["green"].append(_must_pass("storm_green_360_reproduced", _green_storm))

    def _green_missing_contract():
        cell = extract_ddom({"D_DOM": {"value": None, "null_reason": "missing_t_commit"}})
        assert cell["value"] is None and cell["null_reason"], cell
        cell2 = metric_cell(123.0, None, "t_ui", "t_commit")
        assert cell2["value"] is None and "missing_t_commit" in (cell2["null_reason"] or ""), cell2
    out["green"].append(_must_pass("ddom_green_null_and_reason", _green_missing_contract))

    def _green_arm():
        got = judge_arm("clean", [40.0, 45.0, 50.0, 55.0, 60.0])
        assert got["verdict"] == "CONTAMINATION_OR_INSTRUMENT" and got["n"] == 5, got
        got2 = judge_arm("storm", [330.0, 340.0, 350.0, 360.0, 370.0])
        assert got2["verdict"] == "STORM_REPRODUCED" and got2["n"] == 5, got2
    out["green"].append(_must_pass("arm_green_both_bands", _green_arm))

    def _green_ambiguous():
        got = judge_clean(200.0)
        assert got["verdict"] == "UNDECIDABLE_AMBIGUOUS_BAND", got
    out["green"].append(_must_pass("clean_green_200_ambiguous", _green_ambiguous))

    out["ok"] = (len(out["red"]) >= 5 and all(r.get("red") for r in out["red"])
                 and len(out["green"]) >= 4 and all(g.get("green") for g in out["green"]))

    # ---- R16.6 C3: every NEW metric (D_DOM_MO / D_DOM_paint / t_first_feedback_visible)
    # gets its own RED (counterfactual -> AssertionError) + GREEN (positive pass), and the
    # "missing must not read as 0" guard is exercised for each new cell.
    try:
        import c3_metrics_r166 as C3
        c3 = C3.redfirst()
    except Exception as exc:  # noqa: BLE001
        c3 = {"ok": False, "all_ok": False,
              "error": "%s:%s" % (type(exc).__name__, str(exc)[:200]), "checks": []}
    out["c3"] = c3
    out["fields"] = list(out.get("fields") or []) + list(c3.get("fields") or [])
    out["ok"] = bool(out["ok"] and c3.get("ok"))

    # ---- R16.6: analysis gates (paint_ind / root+subtree commit / notify / commit_seq /
    # observer gate / paired gate / paint 15ms-5%-90% / identity / strata) -------------
    try:
        import r166_analysis as A
        rf166 = A.redfirst()
    except Exception as exc:  # noqa: BLE001
        rf166 = {"ok": False, "all_ok": False,
                 "error": "%s:%s" % (type(exc).__name__, str(exc)[:200]), "checks": []}
    out["r166_analysis"] = rf166
    out["fields"] = list(out.get("fields") or []) + list(rf166.get("fields") or [])
    out["ok"] = bool(out["ok"] and rf166.get("ok"))
    return out


if __name__ == "__main__":
    res = run_all()
    path = HERE / "redfirst.json"
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    raise SystemExit(0 if res.get("ok") else 1)
