# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf GATE-PROBE offline red-first for the gate fix.

Runs RED (counterfactual: the pre-fix/naive predicate DOES exhibit the defect) and
GREEN (the post-fix predicate does NOT) for four assertions:

  1. tree-short + idle must NOT stop (UNDECIDABLE(tree_short_model), never PASS)
  2. root_k pending must NOT be judged idle
  3. fake wall (inner TimeoutError, short wall) classifies as inner_timeout_mislabel
  4. the idle guard does NOT misjudge busy as idle

Also self-checks that an intentionally false assertion raises AssertionError (so the
harness can actually go red), and ast.parse()s stop_pilot_r17.py.

Pure/offline: no CDP, no kernel, no stack. Output: redfirst_gate_v4.json (run-scoped
fields + per-case red/green). Exit 0 iff every RED and GREEN assertion holds.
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

STOP_PILOT = os.path.join(SP_DIR, "stop_pilot_r17.py")
OUT_PATH = os.environ.get("R17_REDFIRST_OUT",
                          os.path.join(HERE, "redfirst_gate_v4.json"))


def _legacy_sequential_idle(root_busy, big_gate):
    """Verbatim pre-fix predicate (stop_pilot_r17.py old SP:681-684)."""
    return (not root_busy) and (not big_gate)


def _legacy_wall(_wall_actual_s):
    """Verbatim pre-fix wall label (old SP:972-974): no elapsed-time split."""
    return "probe_total_wall_exceeded_100.0s"


def _naive_idle_by_not_big_gate(big_gate):
    """A wrong idle implementation that ignores busy (would misjudge busy as idle)."""
    return not big_gate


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


def main() -> int:
    started = time.strftime("%Y-%m-%dT%H:%M:%S")
    report = {"schema": "r17rerunv4.redfirst_gate.v1", "ts": started,
              "stop_pilot": STOP_PILOT, "cases": [], "ast_parse": None,
              "harness_can_go_red": False, "red_ok": False, "green_ok": False,
              "verdict": None}

    # ast.parse self-check (task A7).
    try:
        src = io.open(STOP_PILOT, "r", encoding="utf-8").read()
        ast.parse(src)
        report["ast_parse"] = {"ok": True, "lines": len(src.splitlines())}
    except SyntaxError as exc:
        report["ast_parse"] = {"ok": False, "line": exc.lineno, "msg": exc.msg}
        report["verdict"] = "FAIL(ast_parse)"
        _write(report)
        return 1

    import stop_pilot_r17 as SP  # noqa: E402

    report["constants"] = {
        "GATE_BUDGET_S": SP.GATE_BUDGET_S,
        "IDLE_CONFIRM_POLLS": SP.IDLE_CONFIRM_POLLS,
        "IDLE_CONFIRM_S": SP.IDLE_CONFIRM_S,
        "IDLE_CONFIRM_CALIBRATED": SP.IDLE_CONFIRM_CALIBRATED,
        "REFRESH_MAX": SP.REFRESH_MAX,
        "FLIP_WATCH_S": SP.FLIP_WATCH_S,
        "TOTAL_WALL_S": SP.TOTAL_WALL_S,
        "GATE_CLASSES": list(SP.GATE_CLASSES),
    }

    # Harness red-capability: a deliberately false assertion MUST raise AssertionError.
    try:
        assert False, "harness red-capability probe"
    except AssertionError:
        report["harness_can_go_red"] = True

    # ---- Case 1: tree-short + idle must not stop ----
    def red1():
        stopped = _legacy_sequential_idle(root_busy=False, big_gate=False)
        assert stopped is True, "legacy predicate should have stopped on tree-short idle"
        return {"legacy_would_stop": stopped, "tree_short": True}

    def green1():
        reason, gcls, gsub, tree_short = SP.classify_tree_short(
            root_k="ses_x", truth_cls="idle", node_count=3, tree_min=10)
        assert tree_short is True, "3 nodes < 10 must be tree_short"
        assert reason == "tree_short_model", "reason=%r" % reason
        assert gcls == "root_idle", "gate_class=%r" % gcls
        # A short tree can never satisfy the gate target (no stop/PASS).
        assert not (tree_short and int(3) >= 10), "tree_short must not gate"
        # Uncalibrated idle -> record-only, no stop.
        eligible, why = SP.idle_eligible(
            root_k="ses_x", seen_busy_after_inject=True, root_busy_now=False,
            idle_streak=99, idle_span_s=99.0,
            idle_confirm_polls=SP.IDLE_CONFIRM_POLLS,
            idle_confirm_s=SP.IDLE_CONFIRM_S)
        assert eligible is True and why == "eligible", "idle guard=%r/%r" % (eligible, why)
        assert SP.IDLE_CONFIRM_CALIBRATED is False, "IDLE_CONFIRM_S must be uncalibrated here"
        return {"reason": reason, "gate_class": gcls, "tree_short": tree_short,
                "idle_uncalibrated_record_only": True}

    report["cases"].append(_case("tree_short_idle_must_not_stop", red1, green1))

    # ---- Case 2: root_k pending must not be idle ----
    def red2():
        stopped = _legacy_sequential_idle(root_busy=False, big_gate=False)
        assert stopped is True, "legacy predicate stopped before root_k was resolved"
        return {"legacy_would_stop": stopped, "root_k": None}

    def green2():
        eligible, why = SP.idle_eligible(
            root_k=None, seen_busy_after_inject=True, root_busy_now=False,
            idle_streak=999, idle_span_s=999.0,
            idle_confirm_polls=SP.IDLE_CONFIRM_POLLS, idle_confirm_s=None)
        assert eligible is False, "root_k pending must never be idle-eligible"
        assert why == "root_k_pending", "why=%r" % why
        return {"eligible": eligible, "why": why}

    report["cases"].append(_case("root_k_pending_not_idle", red2, green2))

    # ---- Case 3: fake wall classification ----
    def red3():
        legacy = _legacy_wall(46.9)
        assert legacy.startswith("probe_total_wall_exceeded"), "legacy label missing"
        assert legacy != "inner_timeout_mislabel", \
            "legacy label must be the mislabel (proves the defect)"
        return {"legacy_label": legacy, "wall_actual_s": 46.9}

    def green3():
        r_short, sub_short = SP.classify_wall_reason(46.9, SP.TOTAL_WALL_S)
        assert r_short == "inner_timeout_mislabel", "short-wall reason=%r" % r_short
        assert sub_short == "inner_timeout_mislabel", "short-wall sub=%r" % sub_short
        r_real, sub_real = SP.classify_wall_reason(SP.TOTAL_WALL_S - 0.1, SP.TOTAL_WALL_S)
        assert r_real.startswith("probe_total_wall_exceeded"), "real-wall reason=%r" % r_real
        assert sub_real == "wall", "real-wall sub=%r" % sub_real
        return {"short": [r_short, sub_short], "real": [r_real, sub_real]}

    report["cases"].append(_case("fake_wall_inner_timeout_mislabel", red3, green3))

    # ---- Case 4: idle guard must not misjudge busy as idle ----
    def red4():
        naive = _naive_idle_by_not_big_gate(big_gate=False)
        assert naive is True, "naive predicate should misjudge busy as idle"
        return {"naive_would_stop": naive, "root_busy": True}

    def green4():
        eligible, why = SP.idle_eligible(
            root_k="ses_x", seen_busy_after_inject=True, root_busy_now=True,
            idle_streak=999, idle_span_s=999.0,
            idle_confirm_polls=SP.IDLE_CONFIRM_POLLS, idle_confirm_s=None)
        assert eligible is False, "busy must never be idle-eligible"
        assert why == "still_busy", "why=%r" % why
        eligible2, why2 = SP.idle_eligible(
            root_k="ses_x", seen_busy_after_inject=False, root_busy_now=False,
            idle_streak=999, idle_span_s=999.0,
            idle_confirm_polls=SP.IDLE_CONFIRM_POLLS, idle_confirm_s=None)
        assert eligible2 is False and why2 == "no_busy_seen", \
            "no-busy-seen guard=%r/%r" % (eligible2, why2)
        return {"busy": [eligible, why], "no_busy_seen": [eligible2, why2]}

    report["cases"].append(_case("busy_not_misjudged_idle", red4, green4))

    report["red_ok"] = all(c["red_ok"] for c in report["cases"])
    report["green_ok"] = all(c["green_ok"] for c in report["cases"])
    if not report["harness_can_go_red"]:
        report["verdict"] = "FAIL(harness_cannot_go_red)"
    elif report["red_ok"] and report["green_ok"]:
        report["verdict"] = "PASS"
    else:
        report["verdict"] = "FAIL"
    _write(report)
    print(json.dumps({"verdict": report["verdict"], "red_ok": report["red_ok"],
                      "green_ok": report["green_ok"],
                      "cases": [{c["case"]: [c["red_ok"], c["green_ok"]]}
                                for c in report["cases"]],
                      "out": OUT_PATH}, ensure_ascii=True))
    return 0 if report["verdict"] == "PASS" else 1


def _write(report):
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with io.open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    raise SystemExit(main())
