# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf WINDOW -- offline red-first for the calibrated time windows.

No stack, no CDP, no DB. Exercises the pure/offline-testable pieces added for leaf WINDOW:

  1. terminal late but inside the calibrated window  -> selfcheck terminal_ingress passes;
     the SAME late arrival with a too-short budget    -> still count=0 (RED, non-tautology).
  2. terminal never appended                          -> both short and long budgets return
     count=0 (the extension does not fabricate a terminal).
  3. flip early-exit: a readable-but-late flip is NOT truncated; only a sustained unreadable
     streak (after a min elapsed) exits; the calibrated window covers the measured 32.59s
     late flip while the old 30s window did not.
  4. completed bucket + frozen valid predicate are unchanged (v4_common).

Writes `_harness/redfirst_window_v4.json` with per-case RED and GREEN verdicts.
"""
from __future__ import annotations

import asyncio
import ast
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
V4H = HERE if os.path.basename(HERE) == "_harness" and "r17_rerun_v4" in HERE else \
    os.path.join(r"D:\eureka_agent", "test_reports", "r17_rerun_v4_20261122", "_harness")
R17H = os.path.join(r"D:\eureka_agent", "test_reports", "r17", "_harness")
for _p in (R17H, V4H):
    if _p not in sys.path:
        sys.path.insert(0, _p)

STOP_PILOT = os.path.join(R17H, "stop_pilot_r17.py")
OUT = os.path.join(V4H, "redfirst_window_v4.json")


def _fake_reader(counts):
    """Async read fn returning the given count sequence (last repeats)."""
    seq = list(counts)
    state = {"i": 0}

    async def _read(_root_k):
        i = state["i"]
        state["i"] = i + 1
        c = seq[i] if i < len(seq) else seq[-1]
        return {"count": c, "events": (
            [{"reason": "completed", "terminal_id": "t", "terminal_seq": 1,
              "error_code": None, "interrupt_id": None}] if c else [])}
    return _read


def main():
    rep = {"file": OUT, "checks": {}, "verdict": "PASS"}
    report = {"file": OUT, "cases": {}, "ast_parse": None, "verdict": "PASS"}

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
    import v4_common as V4  # noqa: E402

    report["constants"] = {
        "TERMINAL_WAIT_S": SP.TERMINAL_WAIT_S,
        "FLIP_WATCH_S": SP.FLIP_WATCH_S,
        "FLIP_UNREADABLE_STREAK_MAX": SP.FLIP_UNREADABLE_STREAK_MAX,
        "FLIP_UNREADABLE_MIN_S": SP.FLIP_UNREADABLE_MIN_S,
        "FLIP_END_RESERVE_S": SP.FLIP_END_RESERVE_S,
        "POST_GATE_RESERVE_S": SP.POST_GATE_RESERVE_S,
    }

    # harness red-capability: a false assertion must raise.
    try:
        assert False, "harness red-capability probe"
    except AssertionError:
        report["harness_can_go_red"] = True

    # ---- Case 1: terminal late but inside the window => passes; too-short => RED ----
    def case1():
        late_at = 3  # count becomes 1 on the 4th read
        # GREEN: calibrated (enough) budget catches it.
        green = asyncio.run(SP._truth_terminal_wait(
            "ses_x", budget_s=2.0, read=_fake_reader([0, 0, 0, 1])))
        # RED: a budget too small to reach the late append returns 0.
        red = asyncio.run(SP._truth_terminal_wait(
            "ses_x", budget_s=0.05, read=_fake_reader([0, 0, 0, 1])))
        assert late_at >= 1
        assert (green.get("count") or 0) >= 1, "late terminal inside window must be seen"
        assert green.get("terminal_ingress_ok") in (None, True)
        assert (red.get("count") or 0) == 0, "too-short budget must miss the late terminal"
        assert red.get("waited_ms") < green.get("terminal_wait_ms")
        return {"red": {"too_short_count": red.get("count"),
                        "too_short_wait_ms": red.get("waited_ms")},
                "green": {"late_count": green.get("count"),
                          "delay_ms": green.get("terminal_delay_ms"),
                          "budget_ms": green.get("terminal_wait_ms")}}

    # ---- Case 2: terminal never appended => stays 0 for any budget (non-tautology) ----
    def case2():
        never = _fake_reader([0])
        short = asyncio.run(SP._truth_terminal_wait("ses_x", budget_s=0.3, read=never))
        # a "long" budget still returns 0 because the count never becomes 1
        long_ = asyncio.run(SP._truth_terminal_wait("ses_x", budget_s=1.0, read=never))
        assert (short.get("count") or 0) == 0
        assert (long_.get("count") or 0) == 0, "no terminal => never fabricate a pass"
        return {"red": {"short_count": short.get("count")},
                "green": {"long_count": long_.get("count"),
                          "long_wait_ms": long_.get("waited_ms")}}

    # ---- Case 3: flip early-exit guards ----
    def case3():
        est = SP.flip_read_established({"t_page": 1795000000000.0, "present": True,
                                         "state": "running"})
        unest_err = SP.flip_read_established({"error": "TimeoutError:cdp eval"})
        unest_none = SP.flip_read_established({"present": None, "state": None})
        assert est is True, "a landed read (t_page present) is established"
        assert unest_err is False and unest_none is False

        # RED: a single transient null must NOT truncate the watch.
        assert SP.flip_unreadable_exit(1, 2, 7.0, 6.0) is False
        # RED: a null streak before the min-elapsed must NOT truncate.
        assert SP.flip_unreadable_exit(2, 2, 3.0, 6.0) is False
        # GREEN: sustained unreadable streak exits (projection-stale).
        assert SP.flip_unreadable_exit(2, 2, 7.0, 6.0) is True

        # readable-but-late flip (8E S2-02 pattern: all reads established, flip ~32.59s):
        # the streak stays 0 for every readable sample, so it is never early-exited.
        streak = 0
        for _ in range(46):  # ~33s of established "running" reads @ ~0.7s
            streak = 0 if SP.flip_read_established({"t_page": 1.0, "state": "running"}) else streak + 1
        assert streak == 0
        assert SP.flip_unreadable_exit(streak, SP.FLIP_UNREADABLE_STREAK_MAX, 32.6, 6.0) is False

        late = 32.59
        assert late <= SP.FLIP_WATCH_S, "calibrated window must cover the measured late flip"
        assert late > 30.0, "the old 30s window did NOT cover it (this is why we widened)"
        return {"red": {"single_null_exits": False, "early_streak_exits": False,
                        "old_window_covers_late": bool(late <= 30.0)},
                "green": {"streak2_exits": True, "readable_late_not_exit": True,
                          "flip_watch_s": SP.FLIP_WATCH_S, "late_flip_s": late}}

    # ---- Case 4: completed bucket + frozen valid predicate unchanged ----
    def case4():
        completed = {"arm": "root", "verdict": "PASS", "reason": "same_round_stop_measured",
                     "pointer_mode": "real", "dom_click_used": False, "trusted_n": 2,
                     "hit_inAnchor": True, "t_stop_from_trusted": True,
                     "terminal_count": 1, "terminal_reason": "completed",
                     "pre_stop_root_terminal_reason": None, "D_total": 900.0,
                     "max_node": 11, "identity_ms": 0.0, "natural_completion": False}
        # RED (must stay so): a completed terminal is NOT a root-stop KPI sample.
        assert V4.is_natural_completion(completed) is True
        v = V4.validate_sample(completed, "root")
        assert v["valid"] is False and v["invalid_reason"] == "natural_completion"

        # GREEN: an interrupted valid sample is still valid; terminal_count=0 still invalid.
        good = dict(completed, terminal_reason="interrupted")
        assert V4.validate_sample(good, "root")["valid"] is True
        zero = dict(completed, terminal_reason="interrupted", terminal_count=0)
        assert V4.validate_sample(zero, "root")["valid"] is False
        assert V4.validate_sample(zero, "root")["invalid_reason"] == "terminal_count_not_1"
        return {"red": {"completed_is_natural": True, "completed_invalid": "natural_completion"},
                "green": {"interrupted_valid": True, "terminal0_invalid": "terminal_count_not_1"}}

    for name, fn in (("c1_terminal_late_in_window", case1),
                     ("c2_terminal_never", case2),
                     ("c3_flip_early_exit", case3),
                     ("c4_completed_bucket_valid_unchanged", case4)):
        try:
            report["cases"][name] = {"ok": True, "detail": fn()}
        except AssertionError as exc:
            report["cases"][name] = {"ok": False, "error": str(exc)}
            report["verdict"] = "FAIL"
        except Exception as exc:  # noqa: BLE001
            report["cases"][name] = {"ok": False, "error": "%s:%s" % (type(exc).__name__,
                                                                    str(exc)[:200])}
            report["verdict"] = "FAIL"

    report["all_ok"] = all(c.get("ok") for c in report["cases"].values())
    report["red_ok"] = report["all_ok"]
    report["green_ok"] = report["all_ok"]
    report["verdict"] = "PASS" if (report["all_ok"] and report["harness_can_go_red"]) else "FAIL"
    _write(report)
    print(json.dumps({k: report[k] for k in ("verdict", "all_ok", "ast_parse",
                                             "harness_can_go_red", "constants")},
                     ensure_ascii=False, indent=2))
    return 0 if report["verdict"] == "PASS" else 1


def _write(obj):
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    raise SystemExit(main())
