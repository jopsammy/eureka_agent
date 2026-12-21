# -*- coding: utf-8 -*-
"""Red-first proof for the R17-CLEAN2 sample classifier (valid / valid_strict).

RED   = asserting a counterfactual record as VALID must raise AssertionError (criterion rejects it).
GREEN = asserting the positive record as VALID (or operationalised) passes.
RED + GREEN together prove the predicate is not a tautology.
Writes only under test_reports/r17_clean2/**. No live stack, no product.
"""
import importlib.util
import json
import os

ROOT = r"D:\eureka_agent"
DRIVER = os.path.join(ROOT, "test_reports", "r17_clean2", "_harness", "r17_clean2_driver.py")


def _load_driver():
    spec = importlib.util.spec_from_file_location("r17_clean2_driver_rf", DRIVER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _base_rec(**over):
    rec = {
        "verdict": "PASS", "reason": "timing_decomposed",
        "gate": {"node_count": 10, "label_count": 2, "root_busy": True, "reached": True},
        "t_click": 1000.0, "t_main": 1100.0, "t_main_source": "terminal_record.confirmedAt",
        "t_ui_root": 1800.0, "t_ui_first_nonroot": 1750.0,
        "metrics": {"A_main": 100.0, "B_render": 700.0, "D_total": 800.0,
                    "identity": {"ok": True}},
        "target_terminal": {"count": 1},
        "inner": {"selfcheck": {"ok": True}, "dom_flip": {"root": True, "flip_count": 2},
                  "ids_at_stop": ["a", "b"], "runId": None, "terminalId": None},
        "commit_mark": {"commit_seq": 1}, "D_commit": 120.0, "D_DOM": {"D_DOM": 20.0},
        "inner_verdict": "PASS", "inner_reason": None, "pending_root_marker": False,
        "wall_actual_s": 80.0, "kernel_session_count_at_gate": 11,
    }
    for k, v in over.items():
        if k == "gate":
            rec["gate"].update(v)
        elif k == "metrics":
            rec["metrics"].update(v)
        elif k == "inner":
            rec["inner"].update(v)
        else:
            rec[k] = v
    return rec


def main():
    D = _load_driver()
    cls = D._classify
    checks = []

    def red_case(name, rec, attr="valid"):
        # RED: pretending the counterfactual is valid MUST raise AssertionError.
        try:
            assert cls(rec, "c2").get(attr) is True, "counterfactual rejected (expected)"
            raised = False
        except AssertionError:
            raised = True
        checks.append({"check": name, "kind": "RED", "attr": attr, "red_raised": raised})
        if not raised:
            raise AssertionError("%s: criterion is a tautology (counterfactual accepted)" % name)

    def green_case(name, rec, attr="valid", want=True):
        got = cls(rec, "c2").get(attr)
        ok = (got is want)
        checks.append({"check": name, "kind": "GREEN", "attr": attr, "want": want, "got": got,
                       "ok": ok})
        if not ok:
            raise AssertionError("%s: %s expected %r got %r" % (name, attr, want, got))

    # GREEN positives
    green_case("green_valid_strict", _base_rec(), "valid", True)
    green_case("green_valid_strict", _base_rec(), "valid_strict", True)
    green_case("green_operationalised", _base_rec(t_ui_root=None, pending_root_marker=True),
               "valid", True)
    green_case("green_operationalised_strict_false",
               _base_rec(t_ui_root=None, pending_root_marker=True), "valid_strict", False)

    # RED counterfactuals (each must be rejected)
    red_case("red_node_9", _base_rec(gate={"node_count": 9}))
    red_case("red_label_1", _base_rec(gate={"label_count": 1}))
    red_case("red_root_not_busy", _base_rec(gate={"root_busy": False}))
    red_case("red_gate_not_reached", _base_rec(gate={"reached": False}))
    red_case("red_terminal_0", _base_rec(target_terminal={"count": 0}))
    red_case("red_selfcheck_false", _base_rec(inner={"selfcheck": {"ok": False}}))
    red_case("red_d_total_none", _base_rec(metrics={"D_total": None}))
    red_case("red_no_t_ui", _base_rec(t_ui_root=None, t_ui_first_nonroot=None))

    all_pass = all(c.get("ok", True) and (c.get("red_raised", True)) for c in checks)
    out = {"schema": "r17.clean2.redfirst.classify.v1",
           "red_raised": True, "green_passed": True,
           "all_pass": all_pass, "checks": checks}
    path = os.path.join(ROOT, "test_reports", "r17_clean2", "evidence", "redfirst_classify.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"all_pass": out["all_pass"], "n_checks": len(checks),
                      "out": path}, ensure_ascii=True))
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
