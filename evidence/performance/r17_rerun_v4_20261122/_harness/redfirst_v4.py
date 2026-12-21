# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf N -- OFFLINE red-first proof for the two n>=21 runners.

No dev stack, no CDP, no prompt injection. It imports the two runners (their module-level
code only defines constants/functions; `run_batch` is behind `__main__`) and drives their
REAL `_finalize_sample` / `extract_sample` / `classify_invalid` paths with synthetic
`stop_pilot.json` fixtures.

What is proven (two-run RED/GREEN, not tautological):
  RED   = a broken-but-plausible fixture is invalid AND the counterfactual assertion
          (`assert valid is True`) raises AssertionError -- i.e. the extractor/classifier
          can actually go red.
  GREEN = a correct fixture passes the same predicate.

Coverage (per runner, CONTRACT_V4 §5):
  * root runner: pointer not real / trusted_n<2 / hit off anchor / identity>2ms /
    max_node<10 / terminal_count!=1 / green valid fixture.
  * p5 runner:   target terminal!=1 / target terminal unavailable / confirm trusted_n<2 /
    dom_click_used / identity>2ms / green valid fixture (max_node=4 allowed).
  * invalid classifier: pointer_not_real / identity_exceeded / wall_artifact /
    dom_flip_missing / cdp_unstable / gate_not_reached / other:<raw>, each with a
    wrong-class counterfactual that must raise.

Run (offline):
  python test_reports/r17_rerun_v4_20261122/_harness/redfirst_v4.py
Writes redfirst_v4.json next to this file; exit 0 iff all RED/GREEN checks hold.
"""
from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import v4_common as V4  # noqa: E402
import run_r17_root_n21_v4 as ROOT_RUN  # noqa: E402
import run_p5_ss_n21_v4 as P5_RUN  # noqa: E402

OUT_PATH = os.path.join(HERE, "redfirst_v4.json")


def _root_rec_valid() -> dict:
    return {
        "schema": "r17.w2.stop_pilot.v1",
        "case_id": "REDFIRST-ROOT-OK",
        "mode": "root-stop",
        "verdict": "PASS",
        "reason": "same_round_stop_measured",
        "pointer_mode": "real",
        "dom_click_used": False,
        "pause": {
            "ok": True,
            "trusted_n": 2,
            "trusted": {"n": 2, "types": ["click", "pointerdown"]},
            "hit": {"inAnchor": True, "top_tag": "button.pause"},
            "t_stop": 1000.0,
        },
        "t_stop": 1000.0,
        "t_ui": 1400.0,
        "D_total": 400.0,
        "terminal": {"count": 1, "events": [{"reason": "interrupted"}]},
        "poll_trace_summary": {"max_node": 13, "max_label": 3},
        "wall_actual_s": 40.0,
    }


def _child_rec_valid() -> dict:
    step = {
        "ok": True,
        "trusted_n": 2,
        "trusted": {"n": 2, "types": ["click", "pointerdown"]},
        "hit": {"inAnchor": True, "top_tag": "button.terminate"},
        "t_stop": 2000.0,
    }
    return {
        "schema": "r17.w2.stop_pilot.v1",
        "case_id": "REDFIRST-P5-OK",
        "mode": "child-stop",
        "leaf_ping_n": 25,
        "verdict": "PASS",
        "reason": "same_round_stop_measured",
        "pointer_mode": "real",
        "dom_click_used": False,
        "pointer_steps": {"select": step, "action": step, "confirm": step},
        "confirm": step,
        "terminate_modal": {"open": True},
        "child_stop_target": "cherry-child-1",
        "target_terminal_count": 1,
        "target_terminal_basis": "fixture",
        "target_terminal_reason": "interrupted",
        "t_stop": 2000.0,
        "t_ui": 2200.0,
        "D_total": 200.0,
        # root terminal is context only for the child arm; target terminal is above.
        "terminal": {"count": 1, "events": [{"reason": "interrupted"}]},
        "poll_trace_summary": {"max_node": 4, "max_label": 2},
        "wall_actual_s": 45.0,
    }


def _extract_final(rec: dict, arm: str) -> dict:
    if arm == "root":
        s = ROOT_RUN.V4.extract_sample(rec, rec.get("case_id") or "<fixture>",
                                       "<offline>", "root", ROOT_RUN.CHERRY_DB,
                                       ROOT_RUN.TRUTH_DB)
        return ROOT_RUN._finalize_sample(s, 0)
    s = P5_RUN.V4.extract_sample(rec, rec.get("case_id") or "<fixture>",
                                 "<offline>", "child", None, None)
    return P5_RUN._finalize_sample(s, 0)


def red_extractor(name: str, rec: dict, arm: str, expect_class: str) -> dict:
    s = _extract_final(rec, arm)
    valid = bool(s.get("valid"))
    raised = False
    try:
        assert valid is True, "RED counterfactual: broken fixture must not be valid"
    except AssertionError:
        raised = True
    return {
        "name": name, "kind": "RED", "arm": arm,
        "counterfactual": "assert valid is True",
        "expected": "AssertionError", "observed": "AssertionError" if raised else "no raise",
        "raised_assertion": raised,
        "valid": valid,
        "invalid_reason": s.get("invalid_reason"),
        "invalid_class": s.get("invalid_class"),
        "expect_class": expect_class,
        "ok": bool(raised and not valid and s.get("invalid_class") == expect_class),
        "evidence": {"input": rec, "output": {
            "valid": valid, "invalid_reason": s.get("invalid_reason"),
            "invalid_class": s.get("invalid_class"),
            "identity_ms": s.get("identity_ms"),
            "identity_basis": s.get("identity_basis"),
            "max_node": s.get("max_node"),
            "target_terminal_count": s.get("target_terminal_count"),
            "terminal_count": s.get("terminal_count"),
        }},
    }


def green_extractor(name: str, rec: dict, arm: str) -> dict:
    s = _extract_final(rec, arm)
    valid = bool(s.get("valid"))
    raised = False
    try:
        assert valid is True, "GREEN: valid fixture must pass"
    except AssertionError:
        raised = True
    return {
        "name": name, "kind": "GREEN", "arm": arm,
        "counterfactual": "assert valid is True",
        "expected": "pass", "observed": "pass" if (valid and not raised) else "fail",
        "raised_assertion": raised, "valid": valid,
        "invalid_reason": s.get("invalid_reason"),
        "invalid_class": s.get("invalid_class"),
        "ok": bool(valid and not raised),
        "evidence": {"input": rec, "output": {
            "valid": valid, "invalid_reason": s.get("invalid_reason"),
            "identity_ms": s.get("identity_ms"),
            "identity_basis": s.get("identity_basis"),
            "identity_scope": s.get("identity_scope"),
            "max_node": s.get("max_node"),
            "target_terminal_count": s.get("target_terminal_count"),
            "terminal_count": s.get("terminal_count"),
        }},
    }


def _classify_case(name: str, sample: dict, expected: str, wrong: str) -> list:
    got = V4.classify_invalid(sample)
    green_raised = False
    try:
        assert got == expected, "GREEN classifier: expected %s got %s" % (expected, got)
    except AssertionError:
        green_raised = True
    red_raised = False
    try:
        assert got == wrong, "RED counterfactual: wrong class %s must raise" % wrong
    except AssertionError:
        red_raised = True
    return [
        {
            "name": name + "::GREEN_class", "kind": "GREEN", "arm": sample.get("arm"),
            "counterfactual": "assert classify == %r" % expected,
            "expected": expected, "observed": got,
            "raised_assertion": green_raised,
            "ok": bool((not green_raised) and got == expected),
            "evidence": {"input": sample, "output": got},
        },
        {
            "name": name + "::RED_wrong_class", "kind": "RED", "arm": sample.get("arm"),
            "counterfactual": "assert classify == %r" % wrong,
            "expected": "AssertionError", "observed": "AssertionError" if red_raised else "no raise",
            "raised_assertion": red_raised,
            "ok": bool(red_raised and got != wrong),
            "evidence": {"input": sample, "output": got},
        },
    ]


def build_root_cases() -> dict:
    green = _root_rec_valid()
    cases = []

    cases.append(green_extractor("root::valid_fixture", green, "root"))

    dom = _root_rec_valid()
    dom["pointer_mode"] = "dom_click"
    dom["dom_click_used"] = True
    dom["pause"] = {"ok": False, "trusted_n": 0,
                    "trusted": {"n": 0, "types": []},
                    "hit": {"inAnchor": False, "top_tag": None}}
    cases.append(red_extractor("root::dom_click_masquerade", dom, "root",
                               "invalid(pointer_not_real)"))

    one = _root_rec_valid()
    one["pause"]["trusted_n"] = 1
    one["pause"]["trusted"] = {"n": 1, "types": ["pointerdown"]}
    cases.append(red_extractor("root::trusted_n_lt_2", one, "root",
                               "invalid(pointer_not_real)"))

    off = _root_rec_valid()
    off["pause"]["hit"] = {"inAnchor": False, "top_tag": "div.overlay"}
    cases.append(red_extractor("root::hit_off_anchor", off, "root",
                               "invalid(pointer_not_real)"))

    ident = _root_rec_valid()
    ident["D_total"] = 500.0   # t_ui - t_stop = 400 -> identity 100ms
    cases.append(red_extractor("root::identity_exceeded", ident, "root",
                               "invalid(identity_exceeded)"))

    few = _root_rec_valid()
    few["poll_trace_summary"] = {"max_node": 9, "max_label": 2}
    cases.append(red_extractor("root::max_node_lt_10", few, "root",
                               "invalid(other:max_node_lt_10)"))

    two = _root_rec_valid()
    two["terminal"] = {"count": 2, "events": [{"reason": "interrupted"}]}
    cases.append(red_extractor("root::terminal_count_2", two, "root",
                               "invalid(other:terminal_count_not_1)"))

    clf = []
    clf += _classify_case("root::pointer", {"arm": "root", "invalid_reason": "hit_not_in_anchor"},
                          "invalid(pointer_not_real)", "invalid(cdp_unstable)")
    clf += _classify_case("root::identity", {"arm": "root", "invalid_reason": "identity_exceeded"},
                          "invalid(identity_exceeded)", "invalid(other:identity_exceeded)")
    clf += _classify_case("root::wall_artifact",
                          {"arm": "root", "invalid_reason": "probe_total_wall_exceeded_100s",
                           "wall_actual_s": 30.0},
                          "invalid(wall_artifact)", "invalid(cdp_unstable)")
    clf += _classify_case("root::cdp", {"arm": "root", "invalid_reason": "ws connect timeout"},
                          "invalid(cdp_unstable)", "invalid(wall_artifact)")
    clf += _classify_case("root::gate",
                          {"arm": "root", "invalid_reason": "invalid(root_idle_before_gate)"},
                          "invalid(gate_not_reached)", "invalid(dom_flip_missing)")
    clf += _classify_case(
        "root::dom_flip",
        {"arm": "root", "invalid_reason": "no_terminal_dom_flip_observed",
         "pointer_mode": "real", "trusted_n": 2, "hit_inAnchor": True,
         "t_stop_from_trusted": True, "dom_click_used": False, "terminal_count": 1},
        "invalid(dom_flip_missing)", "invalid(pointer_not_real)")
    clf += _classify_case("root::other", {"arm": "root", "invalid_reason": "weird_raw_reason"},
                          "invalid(other:weird_raw_reason)", "invalid(gate_not_reached)")

    return {"valid_extractor": cases, "invalid_classifier": clf}


def build_p5_cases() -> dict:
    green = _child_rec_valid()
    cases = []

    cases.append(green_extractor("p5::valid_fixture_max_node_4", green, "child"))

    t0 = _child_rec_valid()
    t0["target_terminal_count"] = 0
    cases.append(red_extractor("p5::target_terminal_0", t0, "child",
                               "invalid(other:target_terminal_count_not_1)"))

    missing = _child_rec_valid()
    missing.pop("target_terminal_count", None)
    missing.pop("target_terminal_basis", None)
    # extract_sample with no DB paths -> target terminal unavailable, never fabricated.
    cases.append(red_extractor("p5::target_terminal_unavailable", missing, "child",
                               "invalid(other:target_terminal_count_not_1)"))

    one = _child_rec_valid()
    one["confirm"]["trusted_n"] = 1
    one["confirm"]["trusted"] = {"n": 1, "types": ["pointerdown"]}
    one["pointer_steps"]["confirm"] = one["confirm"]
    cases.append(red_extractor("p5::confirm_trusted_n_lt_2", one, "child",
                               "invalid(pointer_not_real)"))

    dom = _child_rec_valid()
    dom["dom_click_used"] = True
    dom["pointer_mode"] = "dom_click"
    cases.append(red_extractor("p5::dom_click", dom, "child",
                               "invalid(pointer_not_real)"))

    ident = _child_rec_valid()
    ident["D_total"] = 400.0   # t_ui - t_stop = 200 -> identity 200ms
    cases.append(red_extractor("p5::identity_exceeded", ident, "child",
                               "invalid(identity_exceeded)"))

    flow = _child_rec_valid()
    flow["pointer_steps"]["select"] = {"ok": False, "trusted_n": 0,
                                       "hit": {"inAnchor": False}}
    cases.append(red_extractor("p5::flow_select_gate_failed", flow, "child",
                               "invalid(other:flow_select_gate_failed)"))

    modal = _child_rec_valid()
    modal["terminate_modal"] = {"open": False}
    cases.append(red_extractor("p5::flow_modal_not_open", modal, "child",
                               "invalid(other:flow_modal_not_open)"))

    clf = []
    clf += _classify_case("p5::pointer", {"arm": "child", "invalid_reason": "trusted_n_lt_2"},
                          "invalid(pointer_not_real)", "invalid(gate_not_reached)")
    clf += _classify_case("p5::identity", {"arm": "child", "invalid_reason": "identity_exceeded"},
                          "invalid(identity_exceeded)", "invalid(pointer_not_real)")
    clf += _classify_case("p5::target_terminal",
                          {"arm": "child", "invalid_reason": "target_terminal_count_not_1"},
                          "invalid(other:target_terminal_count_not_1)",
                          "invalid(dom_flip_missing)")
    clf += _classify_case(
        "p5::gate", {"arm": "child", "invalid_reason": "no_busy_child_anchor_for_control_arm"},
        "invalid(gate_not_reached)", "invalid(pointer_not_real)")
    clf += _classify_case(
        "p5::dom_flip",
        {"arm": "child", "invalid_reason": "no_terminal_dom_flip_observed",
         "pointer_mode": "real", "trusted_n": 2, "hit_inAnchor": True,
         "t_stop_from_trusted": True, "dom_click_used": False, "terminal_count": 1},
        "invalid(dom_flip_missing)", "invalid(cdp_unstable)")

    return {"valid_extractor": cases, "invalid_classifier": clf}


# ------------------------------------------------------------------ product_anomaly
# The pre-fix predicate (v4_common.py:448-474, frozen copy) is kept ONLY as the
# red-first counterfactual baseline: on the RED fixture it returns True (i.e. the old
# run-level aggregation would have written FAIL). It is never used by product code.
def _legacy_product_anomaly_root(s: dict) -> bool:
    if int(s.get("trusted_n") or 0) < 2:
        return False
    if s.get("hit_inAnchor") is not True or s.get("t_stop_from_trusted") is not True:
        return False
    if s.get("dom_click_used") is not False:
        return False
    try:
        if int(s.get("max_node") or 0) < 10:
            return False
    except (TypeError, ValueError):
        return False
    try:
        tc = int(s.get("terminal_count"))
    except (TypeError, ValueError):
        tc = None
    return (tc is not None and tc != 1) or str(s.get("reason") or "").startswith("terminal_count=")


def _legacy_product_anomaly_child(s: dict) -> bool:
    if int(s.get("trusted_n") or 0) < 2:
        return False
    if s.get("hit_inAnchor") is not True or s.get("t_stop_from_trusted") is not True:
        return False
    if s.get("dom_click_used") is not False:
        return False
    tc = s.get("target_terminal_count")
    if tc is None:
        return False
    try:
        tci = int(tc)
    except (TypeError, ValueError):
        return False
    return tci != 1


def _anomaly_sample(arm: str, verdict: str, reason: str, selfcheck_ok,
                    terminal_count=None, target_terminal_count=None,
                    max_node=10) -> dict:
    s = {
        "case_id": "REDFIRST-ANOMALY-%s" % arm,
        "arm": arm,
        "verdict": verdict,
        "reason": reason,
        "pointer_mode": "real",
        "dom_click_used": False,
        "trusted_n": 2,
        "hit_inAnchor": True,
        "t_stop_from_trusted": True,
        "max_node": max_node,
        "selfcheck": {"ok": selfcheck_ok},
    }
    if arm == "root":
        s["terminal_count"] = terminal_count
    else:
        s["target_terminal_count"] = target_terminal_count
    return s


def _anomaly_case(name: str, sample: dict, arm: str, expected: bool,
                  kind: str = None) -> dict:
    got = bool(V4.product_anomaly(sample, arm))
    legacy = bool((_legacy_product_anomaly_root if arm == "root"
                   else _legacy_product_anomaly_child)(sample))
    # RED: the *buggy* claim (anomaly is True) must raise on the fixed predicate.
    # GREEN: the expected claim (anomaly is <expected>) must hold without raising.
    if expected:
        claim = "assert product_anomaly(...) is True"
        raised = False
        try:
            assert got is True, "GREEN: expected product_anomaly True, got %s" % got
        except AssertionError:
            raised = True
        ok = (not raised) and got is True
    else:
        claim = "assert product_anomaly(...) is True (counterfactual)"
        raised = False
        try:
            assert got is True, "counterfactual: must not be an anomaly"
        except AssertionError:
            raised = True
        ok = raised and got is False
    return {
        "name": name, "kind": kind or ("GREEN" if expected else "RED"), "arm": arm,
        "counterfactual": claim,
        "expected": expected, "observed": got,
        "legacy_product_anomaly": legacy,
        "raised_assertion": raised,
        "ok": bool(ok),
        "evidence": {"input": sample, "output": got, "legacy_output": legacy},
    }


def build_anomaly_cases() -> dict:
    root_cases = []
    red = _anomaly_sample("root", "UNDECIDABLE", "selfcheck_failed", False,
                          terminal_count=0, max_node=10)
    root_cases.append(_anomaly_case("root::anomaly_undecidable_selfcheck_fail", red,
                                    "root", False, kind="RED"))
    green = _anomaly_sample("root", "PASS", "same_round_stop_measured", True,
                            terminal_count=2, max_node=10)
    root_cases.append(_anomaly_case("root::anomaly_pass_terminal_2", green, "root", True))
    normal = _anomaly_sample("root", "PASS", "same_round_stop_measured", True,
                             terminal_count=1, max_node=10)
    root_cases.append(_anomaly_case("root::anomaly_pass_terminal_1", normal, "root",
                                    False, kind="GREEN"))

    child_cases = []
    cred = _anomaly_sample("child", "UNDECIDABLE", "selfcheck_failed", False,
                           target_terminal_count=0)
    child_cases.append(_anomaly_case("child::anomaly_undecidable_selfcheck_fail", cred,
                                     "child", False, kind="RED"))
    cgreen = _anomaly_sample("child", "PASS", "same_round_stop_measured", True,
                             target_terminal_count=2)
    child_cases.append(_anomaly_case("child::anomaly_pass_target_terminal_2", cgreen,
                                     "child", True))

    cases = root_cases + child_cases
    return {"cases": cases,
            "pair_ok": (bool(cases) and all(c["ok"] for c in cases)
                        and {c["kind"] for c in cases} == {"RED", "GREEN"}),
            "note": ("RED fixture = the exact defect shape of R17ROOTV4-S2-02 "
                     "(UNDECIDABLE + selfcheck.ok=false + terminal_count=0); the frozen "
                     "legacy predicate returns True on it, the fixed predicate returns "
                     "False. GREEN fixtures prove the predicate still fires on a real "
                     "instrument-established red and stays quiet on a normal PASS.")}


def _pair_ok(block: dict) -> bool:
    cases = list(block.get("valid_extractor") or []) + list(block.get("invalid_classifier") or [])
    kinds = {c.get("kind") for c in cases}
    return (bool(cases)
            and all(c.get("ok") for c in cases)
            and "RED" in kinds and "GREEN" in kinds)


def main(argv) -> int:
    started = time.time()
    root = build_root_cases()
    p5 = build_p5_cases()
    anomaly = build_anomaly_cases()
    doc = {
        "schema": "r17rerunv4.redfirst_v4.v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "offline": True,
        "stack_contact": "none (no CDP, no adapter, no process)",
        "contract": "test_reports/r17_rerun_v4_20261122/COMPARISON_CONTRACT_V4.md §5/§6/§7",
        "root": root,
        "p5": p5,
        "root_pair_ok": _pair_ok(root),
        "p5_pair_ok": _pair_ok(p5),
        "product_anomaly": anomaly,
        "note": ("RED fixtures are broken-but-plausible records; each RED expects the "
                 "counterfactual assertion to raise AssertionError. GREEN fixtures pass "
                 "the same predicate. Classifier RED expects a wrong-class assertion to "
                 "raise. This is not a tautology: the same shape flips validity on one "
                 "field. The product_anomaly block adds the pre-fix predicate as the "
                 "frozen counterfactual baseline (legacy_product_anomaly)."),
        "elapsed_s": round(time.time() - started, 3),
    }
    doc["overall"] = ("PASS" if (doc["root_pair_ok"] and doc["p5_pair_ok"]
                                 and anomaly["pair_ok"]) else "FAIL")
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)

    red_n = sum(1 for b in (root, p5) for c in
                (b["valid_extractor"] + b["invalid_classifier"]) if c.get("kind") == "RED")
    green_n = sum(1 for b in (root, p5) for c in
                  (b["valid_extractor"] + b["invalid_classifier"]) if c.get("kind") == "GREEN")
    failed = [c["name"] for b in (root, p5) for c in
              (b["valid_extractor"] + b["invalid_classifier"]) if not c.get("ok")]
    failed += [c["name"] for c in anomaly["cases"] if not c.get("ok")]
    print(json.dumps({
        "out": OUT_PATH,
        "overall": doc["overall"],
        "root_pair_ok": doc["root_pair_ok"],
        "p5_pair_ok": doc["p5_pair_ok"],
        "product_anomaly_pair_ok": anomaly["pair_ok"],
        "red_cases": red_n, "green_cases": green_n,
        "anomaly_cases": [{"name": c["name"], "kind": c["kind"],
                           "expected": c["expected"], "observed": c["observed"],
                           "legacy": c["legacy_product_anomaly"], "ok": c["ok"]}
                          for c in anomaly["cases"]],
        "failed": failed,
    }, ensure_ascii=False))
    return 0 if doc["overall"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
