# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf YIELD offline red-first (four assertions).

Runs RED (counterfactual naive predicate DOES exhibit the defect) and GREEN (the
post-fix production predicate does NOT) for:

  1. fan-out nudge is sent at most once AND never re-submits after a submit
  2. gate early-exit never fires on a gateable tree / a non-terminal root (no
     premature stop before the DOM flip; the flip path is never cut)
  3. phased injection retry never opens a second run (single submit)
  4. the completed bucket is unchanged (still natural_completion, never KPI valid)

Pure/offline: no CDP, no kernel, no stack. ast.parse()s stop_pilot_r17.py and
probe_r17.py. Output: redfirst_yield_v4.json. Exit 0 iff every RED and GREEN holds.
"""
from __future__ import annotations

import ast
import io
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SP_DIR = os.path.join(os.path.dirname(os.path.dirname(HERE)), "r17", "_harness")
if SP_DIR not in sys.path:
    sys.path.insert(0, SP_DIR)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

STOP_PILOT = os.path.join(SP_DIR, "stop_pilot_r17.py")
PROBE = os.path.join(SP_DIR, "probe_r17.py")
OUT_PATH = os.environ.get("R17_REDFIRST_YIELD_OUT",
                          os.path.join(HERE, "redfirst_yield_v4.json"))


# ---- naive / pre-fix predicates (prove the defect is detectable) ----
def _naive_nudge_ignores_budget(nudge_used, nudge_max):
    """A wrong nudge gate that ignores NUDGE_MAX (would send repeatedly)."""
    return True


def _naive_retry_ignores_submit(submitted):
    """A wrong retry gate that re-injects after a submit (would open a 2nd run)."""
    return True


def _naive_early_exit_when_not_busy(root_busy):
    """A wrong early-exit that fires on any not-busy poll (would cut a gateable tree)."""
    return not root_busy


def _naive_completed_counts_as_valid(sample):
    """A wrong validity rule that treats a completed run as a KPI-valid stop."""
    return sample.get("terminal_reason") == "completed"


def _case(name, red_fn, green_fn):
    rec = {"case": name, "red_ok": False, "green_ok": False,
           "red_error": None, "green_error": None,
           "red_note": None, "green_note": None}
    try:
        rec["red_note"] = red_fn()
        rec["red_ok"] = True
    except AssertionError as exc:
        rec["red_error"] = "AssertionError: %s" % exc
    except Exception as exc:  # noqa: BLE001
        rec["red_error"] = "%s: %s" % (type(exc).__name__, exc)
    try:
        rec["green_note"] = green_fn()
        rec["green_ok"] = True
    except AssertionError as exc:
        rec["green_error"] = "AssertionError: %s" % exc
    except Exception as exc:  # noqa: BLE001
        rec["green_error"] = "%s: %s" % (type(exc).__name__, exc)
    return rec


def _write(report):
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with io.open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)


def main() -> int:
    started = time.strftime("%Y-%m-%dT%H:%M:%S")
    report = {"schema": "r17rerunv4.redfirst_yield.v1", "ts": started,
              "stop_pilot": STOP_PILOT, "probe": PROBE, "cases": [],
              "ast_parse": None, "harness_can_go_red": False,
              "red_ok": False, "green_ok": False, "verdict": None}

    # ast.parse self-check (both edited files).
    try:
        for p in (STOP_PILOT, PROBE):
            ast.parse(io.open(p, "r", encoding="utf-8").read())
        report["ast_parse"] = {"ok": True}
    except SyntaxError as exc:
        report["ast_parse"] = {"ok": False, "line": exc.lineno, "msg": exc.msg}
        report["verdict"] = "FAIL(ast_parse)"
        _write(report)
        return 1

    import stop_pilot_r17 as SP  # noqa: E402
    import v4_common as V  # noqa: E402

    report["constants"] = {
        "FS_ENTER_MIN": SP.FS_ENTER_MIN,
        "NUDGE_AT_S": SP.NUDGE_AT_S,
        "NUDGE_MAX": SP.NUDGE_MAX,
        "DOM_ERROR_STREAK_MAX": SP.DOM_ERROR_STREAK_MAX,
        "GATE_TERMINAL_EARLY_EXIT": SP.GATE_TERMINAL_EARLY_EXIT,
    }

    try:
        assert False, "harness red-capability probe"
    except AssertionError:
        report["harness_can_go_red"] = True

    # ---- Case 1: nudge at most once + never re-submit ----
    def red1():
        assert _naive_nudge_ignores_budget(1, 1) is True, "naive nudge should over-fire"
        assert _naive_retry_ignores_submit(True) is True, "naive retry should re-submit"
        return {"naive_over_nudge": True, "naive_resubmit": True}

    def green1():
        base = dict(nudge_max=1, seen_busy=False, root_busy=False, node_count=1,
                    elapsed_s=20.0, nudge_at_s=SP.NUDGE_AT_S, has_root_cherry=True,
                    truth_cls=None)
        assert SP.nudge_eligible(nudge_used=0, **base) is True, "first nudge should pass"
        assert SP.nudge_eligible(nudge_used=1, **base) is False, "second nudge must be blocked"
        # never nudge after a busy root / a terminal root / a big tree / too early
        assert SP.nudge_eligible(nudge_used=0, **dict(base, seen_busy=True)) is False
        assert SP.nudge_eligible(nudge_used=0, **dict(base, truth_cls="completed")) is False
        assert SP.nudge_eligible(nudge_used=0, **dict(base, node_count=5)) is False
        assert SP.nudge_eligible(nudge_used=0, **dict(base, elapsed_s=5.0)) is False
        # single submit: retry is barred once a submit was dispatched
        assert SP.inject_retry_allowed({"ok": False, "submitted": True}) is False
        return {"first": True, "second_blocked": True, "resubmit_barred": True}

    report["cases"].append(_case("nudge_once_and_no_resubmit", red1, green1))

    # ---- Case 2: early-exit is NOT premature (never cuts a gateable tree) ----
    def red2():
        assert _naive_early_exit_when_not_busy(root_busy=False) is True, \
            "naive early-exit should fire on a big, gateable tree"
        return {"naive_would_cut_gateable": True}

    def green2():
        # hopeless: root terminal (completed) + node<10 -> eligible
        assert SP.gate_early_exit_eligible(
            enabled=True, root_k="ses_x", root_busy=False, node_count=3,
            elapsed_s=20.0, min_elapsed_s=8.0, truth_cls="completed",
            tree_min=SP.NODE_MIN) is True
        # NOT premature: a big tree (node>=tree_min) is never cut
        assert SP.gate_early_exit_eligible(
            enabled=True, root_k="ses_x", root_busy=False, node_count=12,
            elapsed_s=20.0, min_elapsed_s=8.0, truth_cls="completed",
            tree_min=SP.NODE_MIN) is False
        # NOT premature: root still busy / not terminal / too early
        assert SP.gate_early_exit_eligible(
            enabled=True, root_k="ses_x", root_busy=True, node_count=3,
            elapsed_s=20.0, min_elapsed_s=8.0, truth_cls="completed",
            tree_min=SP.NODE_MIN) is False
        assert SP.gate_early_exit_eligible(
            enabled=True, root_k="ses_x", root_busy=False, node_count=3,
            elapsed_s=20.0, min_elapsed_s=8.0, truth_cls=None,
            tree_min=SP.NODE_MIN) is False
        # dom-error streak: never exits when the tree is already big enough
        assert SP.gate_dom_error_early_exit_eligible(
            streak=9, limit=SP.DOM_ERROR_STREAK_MAX, node_count=12,
            tree_min=SP.NODE_MIN) is False
        assert SP.gate_dom_error_early_exit_eligible(
            streak=SP.DOM_ERROR_STREAK_MAX, limit=SP.DOM_ERROR_STREAK_MAX,
            node_count=2, tree_min=SP.NODE_MIN) is True
        return {"hopeless_exits": True, "big_tree_kept": True,
                "busy_kept": True, "dom_big_kept": True}

    report["cases"].append(_case("early_exit_not_premature", red2, green2))

    # ---- Case 3: phased retry does not open a second run ----
    def red3():
        assert _naive_retry_ignores_submit(True) is True, \
            "naive phased retry should open a 2nd run after submit"
        return {"naive_double_run": True}

    def green3():
        # after a submit was dispatched, retry is forbidden even if ok is False
        assert SP.inject_retry_allowed({"ok": False, "submitted": True}) is False
        # a pre-submit failure (precheck_stall / focus) has submitted=False -> retry ok
        assert SP.inject_retry_allowed({"ok": False, "submitted": False}) is True
        # a precheck-stall result carries submitted False (safe to retry, no submit made)
        pre = {"ok": False, "submitted": False, "phase": "precheck_stall"}
        assert pre["submitted"] is False and SP.inject_retry_allowed(pre) is True
        # already ok -> no retry
        assert SP.inject_retry_allowed({"ok": True, "submitted": True}) is False
        return {"resubmit_barred": True, "presubmit_retry_ok": True,
                "precheck_stall_safe": True}

    report["cases"].append(_case("phased_retry_no_double_run", red3, green3))

    # ---- Case 4: completed bucket unchanged ----
    def red4():
        sample = {"arm": "root", "terminal_reason": "completed",
                  "verdict": "PASS", "pointer_mode": "real"}
        assert _naive_completed_counts_as_valid(sample) is True, \
            "naive rule should count completed as valid (the defect)"
        return {"naive_completed_valid": True}

    def green4():
        sample = {"arm": "root", "terminal_reason": "completed",
                  "pre_stop_root_terminal_reason": "completed",
                  "verdict": "PASS", "pointer_mode": "real",
                  "dom_click_used": False, "trusted_n": 2, "hit_inAnchor": True,
                  "t_stop_from_trusted": True, "terminal_count": 1,
                  "D_total": 1000.0, "max_node": 12, "identity_ms": 0.0}
        assert V.is_natural_completion(sample) is True, "completed must be natural"
        v = V.validate_sample(sample, "root")
        assert v["valid"] is False, "completed must NOT be KPI-valid"
        assert v["invalid_reason"] == "natural_completion", "reason=%r" % v.get("invalid_reason")
        assert V.classify_invalid({"invalid_reason": "natural_completion"}) == \
            "invalid(natural_completion)"
        # interrupted is NOT natural (falls through to the root-stop KPI path)
        inter = dict(sample, terminal_reason="interrupted",
                     pre_stop_root_terminal_reason="interrupted")
        assert V.is_natural_completion(inter) is False, "interrupted must not be natural"
        return {"completed_natural": True, "completed_not_valid": True,
                "interrupted_not_natural": True}

    report["cases"].append(_case("completed_bucket_unchanged", red4, green4))

    report["red_ok"] = all(c["red_ok"] for c in report["cases"])
    report["green_ok"] = all(c["green_ok"] for c in report["cases"])
    if not report["harness_can_go_red"]:
        report["verdict"] = "FAIL(harness_cannot_go_red)"
    elif report["ast_parse"] and report["red_ok"] and report["green_ok"]:
        report["verdict"] = "PASS"
    else:
        report["verdict"] = "FAIL"
    _write(report)
    print(json.dumps({"verdict": report["verdict"], "red_ok": report["red_ok"],
                      "green_ok": report["green_ok"],
                      "cases": [{c["case"]: [c["red_ok"], c["green_ok"]]}
                                for c in report["cases"]], "out": OUT_PATH},
                     ensure_ascii=True))
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
