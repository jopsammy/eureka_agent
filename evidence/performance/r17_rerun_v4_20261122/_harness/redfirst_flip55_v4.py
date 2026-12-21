# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf FLIP55 -- offline red-first for the 41s -> 55s flip window.

No stack, no CDP, no DB. Exercises the REAL harness code paths that the 55s change touches:

  1. a flip that lands LATE (50s) is inside the 55s window but NOT inside the old 41s window
     (RED non-tautology: the same predicate on the pre-change constant misses it) -- and the
     configured constant is now 55;
  2. a never-flip root stays invalid (`no_terminal_dom_flip_observed`), never fabricated into
     a stop; the window extension cannot make the predicate tautological;
  3. a DOM `succeeded` (or `completed`) is still NOT a stop terminal (probe FLIP_POLICY twin
     `flip_py`), and the new `dom_succeeded_vs_interrupted` label fires only for a DOM
     succeeded / kernel interrupted disagreement -- such a sample is still invalid;
  4. the completed bucket + frozen valid predicate are unchanged (v4_common), and the 55s
     window is self-clamped to the case deadline (code-level wall preserved).

Run BEFORE the edit -> verdict FAIL (FLIP_WATCH_S is 41 and the new helpers are absent):
that is the RED proof. Run AFTER the edit -> verdict PASS (GREEN).

Writes `redfirst_flip55_v4.json` (or --out). ast.parse is performed on stop_pilot_r17.py.
"""
from __future__ import annotations

import ast
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
V4H = (HERE if (os.path.basename(HERE) == "_harness" and "r17_rerun_v4" in HERE)
       else os.path.join(r"D:\eureka_agent", "test_reports", "r17_rerun_v4_20261122",
                         "_harness"))
R17H = os.path.join(r"D:\eureka_agent", "test_reports", "r17", "_harness")
for _p in (R17H, V4H):
    if _p not in sys.path:
        sys.path.insert(0, _p)

STOP_PILOT = os.path.join(R17H, "stop_pilot_r17.py")
DEFAULT_OUT = os.path.join(V4H, "redfirst_flip55_v4.json")
OLD_WINDOW_S = 41.0
NEW_WINDOW_S = 55.0


def _write(path, obj):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    out = DEFAULT_OUT
    if "--out" in argv:
        i = argv.index("--out")
        if i + 1 < len(argv):
            out = argv[i + 1]
    report = {"file": out, "checks": {}, "ast_parse": {}, "constants": {},
              "harness_can_go_red": False, "verdict": "PASS"}

    # ---- ast.parse the file under test + this file ----
    try:
        src = io.open(STOP_PILOT, "r", encoding="utf-8").read()
        ast.parse(src)
        ast.parse(io.open(os.path.abspath(__file__), "r", encoding="utf-8").read())
        report["ast_parse"] = {"ok": True, "stop_pilot_lines": len(src.splitlines())}
    except SyntaxError as exc:
        report["ast_parse"] = {"ok": False, "line": exc.lineno, "msg": exc.msg}
        report["verdict"] = "FAIL(ast_parse)"
        _write(out, report)
        print(json.dumps({"verdict": report["verdict"], "ast_parse": report["ast_parse"]},
                         ensure_ascii=False))
        return 1

    import stop_pilot_r17 as SP  # noqa: E402
    import v4_common as V4  # noqa: E402
    import probe_r17 as P  # noqa: E402

    fw = getattr(SP, "FLIP_WATCH_S", None)
    fwe = getattr(SP, "flip_watch_end", None)
    fow = getattr(SP, "flip_observed_within", None)
    flr = getattr(SP, "flip_late_rescued", None)
    dsi = getattr(SP, "dom_succeeded_vs_interrupted", None)
    report["constants"] = {
        "FLIP_WATCH_S": fw,
        "old_window_s": OLD_WINDOW_S,
        "new_window_s": NEW_WINDOW_S,
        "FLIP_END_RESERVE_S": getattr(SP, "FLIP_END_RESERVE_S", None),
        "POST_GATE_RESERVE_S": getattr(SP, "POST_GATE_RESERVE_S", None),
        "TOTAL_WALL_S": getattr(SP, "TOTAL_WALL_S", None),
        "helpers_present": {"flip_watch_end": fwe is not None,
                            "flip_observed_within": fow is not None,
                            "flip_late_rescued": flr is not None,
                            "dom_succeeded_vs_interrupted": dsi is not None},
    }

    # harness red-capability: a false assertion must raise
    try:
        assert False, "harness red-capability probe"
    except AssertionError:
        report["harness_can_go_red"] = True

    # ---- fixture: a valid interrupted root-stop record (frozen predicate baseline) ----
    GOOD = {
        "arm": "root", "verdict": "PASS", "reason": "same_round_stop_measured",
        "pointer_mode": "real", "dom_click_used": False, "trusted_n": 2,
        "hit_inAnchor": True, "t_stop_from_trusted": True, "terminal_count": 1,
        "terminal_reason": "interrupted", "pre_stop_root_terminal_reason": None,
        "D_total": 900.0, "max_node": 11, "identity_ms": 0.0, "natural_completion": False,
        "t_ui": 1795000000900.0, "t_stop": 1795000000000.0,
    }

    def case_new_constant():
        assert fw == NEW_WINDOW_S, "FLIP_WATCH_S must be %s (got %r)" % (NEW_WINDOW_S, fw)
        return {"red": {"configured_before_change_s": OLD_WINDOW_S},
                "green": {"configured_now_s": fw}}

    def case_late_flip_50s():
        assert fow is not None and fwe is not None and flr is not None, \
            "flip55 helpers missing (flip_observed_within/flip_watch_end/flip_late_rescued)"
        budget = fwe(1000.0, 1400.0) - 1000.0
        assert round(budget, 3) == NEW_WINDOW_S, \
            "a far deadline must grant the full %ss (got %r)" % (NEW_WINDOW_S, budget)
        green = fow(50.0, fw)
        red = fow(50.0, OLD_WINDOW_S)
        assert green is True, "a 50s flip must be inside the 55s window"
        assert red is False, "the old 41s window must MISS the 50s flip (non-tautology)"
        assert flr(50.0) is True
        assert flr(50.0, window_s=OLD_WINDOW_S) is False
        assert flr(30.0) is False, "a prompt flip is not a late rescue"
        assert flr(None) is None, "no flip -> not applicable, never True"
        return {"red": {"old_window_covers_50s": red},
                "green": {"new_window_covers_50s": green, "granted_budget_s": budget}}

    def case_deadline_clamp():
        assert fwe is not None, "flip_watch_end missing"
        reserve = getattr(SP, "FLIP_END_RESERVE_S", 10.0)
        # a deadline that only leaves 30s must clamp below 55 (code-level wall preserved)
        end_short = fwe(100.0, 130.0)
        assert end_short == 130.0 - reserve, "clamp must stop at deadline-reserve"
        assert end_short - 100.0 < NEW_WINDOW_S
        # never beyond the configured window nor the deadline reserve, for realistic points
        for obs, dl in ((0.0, 118.0), (39.0, 118.0), (53.0, 118.0), (62.0, 118.0),
                        (78.0, 118.0)):
            end = fwe(obs, dl)
            assert end - obs <= NEW_WINDOW_S + 1e-9, "window must never exceed 55s"
            assert end <= dl - reserve + 1e-9, "window must never cross deadline-reserve"
        return {"red": {"short_deadline_budget_s": round(end_short - 100.0, 3)},
                "green": {"clamped_budgets": {str(o): round(fwe(o, d) - o, 3)
                                              for o, d in ((0.0, 118.0), (62.0, 118.0),
                                                           (78.0, 118.0))}}}

    def case_never_flip_invalid():
        assert fow is not None, "flip_observed_within missing"
        assert P.flip_py({"state": "running", "activity": "running"}) is None
        assert P.flip_py({"state": "waiting_children"}) is None
        assert fow(None, fw) is False, "no flip can never be 'observed within'"
        s = dict(GOOD, verdict="UNDECIDABLE", reason="no_terminal_dom_flip_observed",
                 t_ui=None, D_total=None, root_dom_no_flip=True)
        v = V4.validate_sample(s, "root")
        assert v["valid"] is False, "a never-flip root must stay invalid"
        assert v["invalid_reason"] == "no_terminal_dom_flip_observed"
        return {"red": {"never_flip_valid": v["valid"]},
                "green": {"never_flip_invalid_reason": v["invalid_reason"]}}

    def case_succeeded_not_stop():
        assert P.flip_py({"state": "succeeded"}) is None, \
            "DOM succeeded must NOT be a stop terminal"
        assert P.flip_py({"activity": "completed"}) is None, \
            "DOM activity completed must NOT be a stop terminal"
        assert P.flip_py({"state": "cancelled"}) == "state:cancelled"
        assert P.flip_py({"activity": "terminal"}) == "activity:terminal"
        assert P.flip_py({"node_terminal": "failed"}) == "node_terminal:failed"
        nt = P.FLIP_POLICY["never_terminal"]
        assert "succeeded" in nt and "completed" in nt
        assert "succeeded" not in P.FLIP_POLICY["states_terminal"]
        assert "completed" not in P.FLIP_POLICY["states_terminal"]

        assert dsi is not None, "dom_succeeded_vs_interrupted missing"
        dom_succ = {"present": True, "state": "succeeded", "activity": "completed",
                    "terminated": "false", "node_terminal": None}
        flag = dsi(t_ui=None, dom_end=dom_succ,
                   timeline=[{"state": "succeeded", "activity": "completed"}],
                   terminal_reason="interrupted")
        assert flag is True, "DOM succeeded + kernel interrupted must be labelled"
        assert dsi(t_ui=None, dom_end=dom_succ, timeline=[],
                   terminal_reason="completed") is False, \
            "completed is the natural bucket, not a succeeded-vs-interrupted disagreement"
        assert dsi(t_ui=1795000000900.0, dom_end=dom_succ, timeline=[],
                   terminal_reason="interrupted") is False, \
            "a recorded flip t_ui means this is not the no-flip disagreement shape"
        return {"red": {"succeeded_is_terminal": False},
                "green": {"dom_succeeded_vs_interrupted": flag,
                          "succeeded_cancelled_is_terminal": P.flip_py(
                              {"state": "cancelled"})}}

    def case_completed_bucket_unchanged():
        comp = dict(GOOD, terminal_reason="completed")
        assert V4.is_natural_completion(comp) is True
        v = V4.validate_sample(comp, "root")
        assert v["valid"] is False and v["invalid_reason"] == "natural_completion"
        good = dict(GOOD, terminal_reason="interrupted")
        assert V4.validate_sample(good, "root")["valid"] is True
        zero = dict(good, terminal_count=0)
        zv = V4.validate_sample(zero, "root")
        assert zv["valid"] is False and zv["invalid_reason"] == "terminal_count_not_1"
        return {"red": {"completed_valid": v["valid"]},
                "green": {"completed_invalid_reason": v["invalid_reason"],
                          "interrupted_valid": True,
                          "terminal0_invalid": zv["invalid_reason"]}}

    for name, fn in (("c0_flip_window_constant_55", case_new_constant),
                     ("c1_late_flip_50s_in_55_window", case_late_flip_50s),
                     ("c2_deadline_clamp_keeps_case_wall", case_deadline_clamp),
                     ("c3_never_flip_stays_invalid", case_never_flip_invalid),
                     ("c4_succeeded_not_stop", case_succeeded_not_stop),
                     ("c5_completed_bucket_unchanged", case_completed_bucket_unchanged)):
        try:
            report["checks"][name] = {"ok": True, "detail": fn()}
        except AssertionError as exc:
            report["checks"][name] = {"ok": False, "error": str(exc)}
            report["verdict"] = "FAIL"
        except Exception as exc:  # noqa: BLE001
            report["checks"][name] = {"ok": False,
                                      "error": "%s:%s" % (type(exc).__name__,
                                                          str(exc)[:220])}
            report["verdict"] = "FAIL"

    report["all_ok"] = all(c.get("ok") for c in report["checks"].values())
    report["red_ok"] = bool(report["all_ok"] and report["harness_can_go_red"])
    report["green_ok"] = bool(report["all_ok"] and report["ast_parse"].get("ok"))
    report["verdict"] = ("PASS" if (report["all_ok"] and report["harness_can_go_red"]
                                    and report["ast_parse"].get("ok")) else "FAIL")
    _write(out, report)
    print(json.dumps({k: report[k] for k in ("verdict", "all_ok", "file", "ast_parse",
                                             "harness_can_go_red", "constants")},
                     ensure_ascii=False, indent=2))
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
