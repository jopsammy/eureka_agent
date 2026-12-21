# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf UD-SAMPLE (C) -- offline red-first for the completed bucket.

Proves, WITHOUT a live stack, that the new `natural_completion` bucket logic is real and
non-tautological:
  * GREEN: root truth terminal reason==completed  -> invalid(natural_completion), class
    invalid(natural_completion), is_natural_completion True, NOT a root-stop KPI sample.
  * GREEN: interrupted / failed                  -> NOT natural; remains root-stop eligible
    (the frozen VALID predicate still accepts a fully-valid interrupted/failed sample).
  * RED (counterfactual): the assertion that a completed sample IS a KPI sample must raise;
    that an interrupted sample IS natural must raise; that classify maps natural_completion
    to something else must raise; and the single-marker ablation (same sample minus the
    completed marker -> valid True) proves the exclusion is caused by the marker.

This is harness-level evidence only; it makes no product PASS/FAIL claim.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import v4_common as V4  # noqa: E402


def base_valid_root(**over):
    """A frozen-VALID-acceptable root sample (interrupted by default = still KPI)."""
    s = {
        "arm": "root", "verdict": "PASS", "reason": None,
        "pointer_mode": "real", "dom_click_used": False,
        "trusted_n": 2, "hit_inAnchor": True, "t_stop_from_trusted": True,
        "terminal_count": 1, "terminal_reason": "interrupted",
        "D_total": 123.4, "max_node": 12, "identity_ms": 0.5,
        "pre_stop_root_terminal_reason": None, "natural_completion": None,
    }
    s.update(over)
    return s


def run():
    res = {"ts": None, "green": [], "red": [], "green_fail_n": 0, "red_fail_n": 0}
    import time
    res["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")

    completed = base_valid_root(pre_stop_root_terminal_reason="completed",
                                terminal_reason="completed")
    interrupted = base_valid_root(terminal_reason="interrupted")
    failed = base_valid_root(pre_stop_root_terminal_reason="failed",
                             terminal_reason="failed")

    def green(name, fn):
        try:
            detail = fn()
            res["green"].append({"name": name, "ok": True, "detail": detail})
        except AssertionError as exc:
            res["green_fail_n"] += 1
            res["green"].append({"name": name, "ok": False, "error": str(exc)[:300]})

    def red(name, fn):
        try:
            fn()
            res["red_fail_n"] += 1
            res["red"].append({"name": name, "observed": "no_assertion_RAISED_bad",
                               "ok": False})
        except AssertionError as exc:
            res["red"].append({"name": name, "observed": "assertion_error_as_expected",
                               "message": str(exc)[:300], "ok": True})

    # ---- GREEN -------------------------------------------------------------
    def g_completed_not_kpi():
        j = V4.validate_sample(completed, "root")
        assert j["valid"] is False, "completed must not be KPI-valid: %r" % j
        assert j["invalid_reason"] == "natural_completion", j
        assert V4.is_natural_completion(completed) is True
        assert V4.classify_invalid({"invalid_reason": j["invalid_reason"]}) \
            == "invalid(natural_completion)"
        return {"valid": j["valid"], "invalid_reason": j["invalid_reason"],
                "class": "invalid(natural_completion)"}
    green("completed_is_natural_completion_not_kpi", g_completed_not_kpi)

    def g_interrupted_still_kpi():
        j = V4.validate_sample(interrupted, "root")
        assert j["valid"] is True, "interrupted fully-valid sample must stay KPI: %r" % j
        assert V4.is_natural_completion(interrupted) is False
        return {"valid": j["valid"]}
    green("interrupted_still_root_stop_kpi", g_interrupted_still_kpi)

    def g_failed_not_natural():
        assert V4.is_natural_completion(failed) is False, "failed must NOT be natural"
        j = V4.validate_sample(failed, "root")
        assert j["valid"] is True, "failed fully-valid sample must stay root-stop: %r" % j
        return {"is_natural": False, "valid": j["valid"]}
    green("failed_not_natural_still_root_stop", g_failed_not_natural)

    def g_pre_stop_completed_even_if_observed_other():
        # pre-stop completed alone must exclude even if observed terminal was interrupted
        s = base_valid_root(pre_stop_root_terminal_reason="completed",
                            terminal_reason="interrupted")
        j = V4.validate_sample(s, "root")
        assert j["valid"] is False and j["invalid_reason"] == "natural_completion", j
        return {"valid": j["valid"], "invalid_reason": j["invalid_reason"]}
    green("pre_stop_completed_is_decisive", g_pre_stop_completed_even_if_observed_other)

    def g_ablation_single_marker():
        # same sample, ONLY the completion marker removed -> becomes valid (non-tautology)
        jj = V4.validate_sample(base_valid_root(terminal_reason="interrupted"), "root")
        jc = V4.validate_sample(completed, "root")
        assert jj["valid"] is True and jc["valid"] is False, (jj, jc)
        return {"without_marker_valid": jj["valid"], "with_marker_valid": jc["valid"]}
    green("single_marker_ablation_flips_validity", g_ablation_single_marker)

    # ---- RED (counterfactual; each MUST raise) -----------------------------
    def r1():
        assert V4.validate_sample(completed, "root")["valid"] is True, \
            "counterfactual: completed mistaken as KPI"
    red("red_completed_is_not_kpi", r1)

    def r2():
        assert V4.is_natural_completion(interrupted) is True, \
            "counterfactual: interrupted mistaken as natural completion"
    red("red_interrupted_is_not_natural", r2)

    def r3():
        assert V4.classify_invalid({"invalid_reason": "natural_completion"}) \
            != "invalid(natural_completion)", \
            "counterfactual: classify must map to invalid(natural_completion)"
    red("red_classify_maps_natural_completion", r3)

    def r4():
        assert V4.is_natural_completion(failed) is True, \
            "counterfactual: failed mistaken as natural completion"
    red("red_failed_is_not_natural", r4)

    res["green_n"] = len(res["green"])
    res["red_n"] = len(res["red"])
    res["all_ok"] = (res["green_fail_n"] == 0 and res["red_fail_n"] == 0)
    return res


if __name__ == "__main__":
    out = run()
    path = os.path.join(HERE, "redfirst_completed_v4.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"green_n": out["green_n"], "green_fail_n": out["green_fail_n"],
                      "red_n": out["red_n"], "red_fail_n": out["red_fail_n"],
                      "all_ok": out["all_ok"], "out": path}, ensure_ascii=True))
    raise SystemExit(0 if out["all_ok"] else 3)
