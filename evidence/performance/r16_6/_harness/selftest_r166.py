# -*- coding: utf-8 -*-
"""R16.6 harness self-test (PURE PYTHON — no dev instance, no CDP, no bridge/kernel).

Exercises the SAME analysis functions the live aggregator uses (`r166_analysis.py`) on
synthetic `case.json`-shaped data, so the aggregation / stratification / paint-ratio /
identity / paired oracles are provably non-tautological before any live sample is spent.

Also performs static checks on the copy-modified harness (required switches/tokens exist,
default-OFF guards are present, shared restart is impossible, residue scope is this stack).

Writes `selftest.json` next to this file.
"""
from __future__ import annotations

import json
import os
import py_compile
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "selftest.json")

import r166_analysis as A  # noqa: E402


def _mk(name, d_total=400.0, a=100.0, b=300.0, mo=150.0, paint=200.0,
        valid=True, reason=None, observer="off", variant="C0-OFF", order=0,
        paint_ind=None, instr=None):
    c = {"case": name, "idx": order, "valid": bool(valid),
         "sample_status": "OK" if valid else "UNDECIDABLE", "sample_reason": reason,
         "observer_mode": observer, "variant": variant, "order_index": order,
         "t_ui": 1400.0, "t_commit": 1200.0,
         "metrics": {"D_total": d_total, "A_main": a, "B_render": b,
                     "D_commit": 50.0, "D_DOM": mo},
         "c3": {"D_DOM_MO": {"value": mo, "null_reason": None},
                "D_DOM_paint": ({"value": paint, "null_reason": None} if paint is not None
                                else {"value": None,
                                      "null_reason": "observer_off_paint_mark_not_read"}),
                "identity": {"evaluable": True,
                             "ok": abs((a + b) - d_total) <= A.IDENTITY_TOL_MS,
                             "abs_err": abs((a + b) - d_total)}}}
    if paint_ind is not None:
        c["paint_ind"] = paint_ind
    if instr is not None:
        c["instr"] = instr
    return c


def _paint(name, ind_gap, raf, ok=True, after_ui=True):
    return _mk(name, paint=raf,
               paint_ind={"enabled": True, "t_paint_ind": ind_gap, "t_paint_ind_abs": 1200.0 + ind_gap,
                          "t_commit": 1200.0, "after_ui": after_ui,
                          "uncertainty_ms": 6.0,
                          "selfcheck": {"ok": ok, "bytes_ok": ok, "hash_ok": ok,
                                        "clip_ok": ok}})


def _instr(name, root=4, sub=2, cluster=3, session=2, cseq=1):
    return _mk(name, instr={
        "root_commit_count": {"value": root,
                              "null_reason": None if root is not None else "no_hook"},
        "subtree_commit_count": {"value": sub,
                                 "null_reason": None if sub is not None else "no_hook"},
        "instrument_seq": {"value": 9, "null_reason": None},
        "commit_seq": {"value": cseq,
                       "null_reason": None if cseq is not None else "f02seq_not_captured"},
        "notify_sources": {"cluster": cluster, "session": session,
                           "null_reason": None},
        "runId": {"value": "run-1", "null_reason": None},
        "terminalId": {"value": "term-1", "null_reason": None},
        "selfcheck": {"hook_present": True},
    })


def _check(name, fn):
    try:
        detail = fn()
        return {"name": name, "ok": True, "detail": detail}
    except AssertionError as exc:
        return {"name": name, "ok": False, "detail": str(exc)[:300]}
    except Exception as exc:  # noqa: BLE001
        return {"name": name, "ok": False, "detail": "%s:%s" % (type(exc).__name__,
                                                               str(exc)[:200])}


# ------------------------------------------------------------------ synthetic cases
def t_identity():
    cases = [_mk("i1"), _mk("i2", d_total=300.0, a=90.0, b=210.0)]
    rep = A.identity_report(cases)
    assert rep["n_evaluable"] == 2 and rep["ok"] is True, rep
    assert rep["max_abs_err"] == 0.0, rep
    bad = [_mk("i3", d_total=400.0, a=100.0, b=305.0)]
    rep2 = A.identity_report(bad)
    assert rep2["ok"] is False and rep2["n_failed"] == 1, rep2
    assert A.identity_report([])["ok"] is None, "empty identity must be None, not True/False"


def t_strata():
    bare = _mk("s1", valid=False, reason="ui_anchor_zero_no_render_defect_claim")
    bare["metrics"] = {}
    bare["c3"] = {"D_DOM_MO": {"value": None, "null_reason": "missing_t_commit"}}
    cases = [
        bare,
        _mk("s2", valid=False, reason="route_mismatch:chunk!=dedicated"),
        _mk("s3", valid=False, reason="BLOCKED(resource_avail_low:5000)"),
        _mk("s4", valid=True),
    ]
    rep = A.strata_report(cases)
    assert rep["attempted"] == 4 and rep["valid"] == 1 and rep["invalid"] == 3, rep
    assert rep["strata"]["ui_anchor_zero"]["n"] == 1, rep["strata"]
    assert rep["strata"]["route_mismatch"]["n"] == 1, rep["strata"]
    assert rep["strata"]["resource"]["n"] == 1, rep["strata"]
    # a bare invalid row (no metric survived) must stay None, never 0
    assert rep["strata"]["ui_anchor_zero"]["d_total_mean"] is None, rep["strata"]
    # a partial metric that survived is reported (and its n is explicit)
    assert rep["strata"]["route_mismatch"]["d_total_mean"] == 400.0, rep["strata"]


def t_paint_ratio():
    # 15ms absolute hit
    rep = A.paint_report([_paint("p1", 210.0, 200.0)])
    assert rep["n_judged"] == 1 and rep["rows"][0]["hit_15ms"] is True, rep
    # 5% relative hit (100ms on a 2000ms mark is 5%)
    rep = A.paint_report([_paint("p2", 2100.0, 2000.0)])
    assert rep["rows"][0]["hit_5pct"] is True and rep["rows"][0]["hit"] is True, rep
    # miss
    rep = A.paint_report([_paint("p3", 400.0, 200.0)])
    assert rep["rows"][0]["hit"] is False, rep
    # gate: 9/10 -> PASS; 8/10 -> FAIL; 0 samples -> UNDECIDABLE
    nine = [_paint("h%d" % i, 205.0, 200.0) for i in range(9)] + [_paint("m", 400.0, 200.0)]
    assert A.paint_gate(9, 10)["verdict"] == "PASS"
    assert A.paint_report(nine)["gate"]["verdict"] == "PASS", A.paint_report(nine)["gate"]
    assert A.paint_gate(8, 10)["verdict"] == "FAIL"
    assert A.paint_gate(0, 0)["verdict"] == "UNDECIDABLE"
    # missing / selfcheck-failed rows never enter the denominator
    bad = _mk("pb", paint_ind={"enabled": True, "t_paint_ind": None,
                               "null_reason": "screenshot_unavailable",
                               "selfcheck": {"ok": False}})
    rep = A.paint_report([bad])
    assert rep["n_judged"] == 0 and rep["gate"]["verdict"] == "UNDECIDABLE", rep


def t_observer_gate():
    assert A.observer_gate(12.0, 10)["verdict"] == "WITHIN_15MS"
    g = A.observer_gate(16.0, 10)
    assert g["verdict"] == "EXCEEDS_15MS" and g["off_is_product_baseline"] is True, g
    assert A.observer_gate(None, 10)["verdict"] == "UNDECIDABLE"


def t_paired():
    def pair(gain, n, mo_gain=50.0):
        out = []
        for i in range(n):
            out.append(_mk("a%d" % i, variant="C0", order=2 * i,
                           d_total=500.0, mo=200.0))
            out.append(_mk("b%d" % i, variant="C2", order=2 * i + 1,
                           d_total=500.0 - gain, mo=200.0 - mo_gain))
        return out

    thr = {"D_total_gain_ms": A.C2_TOTAL_GAIN_MS,
           "D_DOM_MO_gain_ms": A.C2_DDOM_GAIN_MS}
    rep = A.paired_report(pair(100.0, 4), thresholds=thr)
    assert rep["n_pairs"] == 4 and rep["verdict"] == "PASS", rep
    assert rep["D_total_gain_p50"] == 100.0 and rep["D_DOM_MO_gain_p50"] == 50.0, rep
    assert A.paired_report(pair(30.0, 4), thresholds=thr)["verdict"] == "FAIL"
    assert A.paired_report(pair(100.0, 1), thresholds=thr)["verdict"] == "UNDECIDABLE"
    # incomplete pairs are dropped, not padded with zeros
    cases = pair(100.0, 3) + [_mk("a3", variant="C0", order=8)]
    rep = A.paired_report(cases, thresholds=thr)
    assert rep["n_pairs"] == 3 and rep["n_a"] == 4 and rep["n_b"] == 3, rep
    # explicit pair names
    named = [_mk("x1", variant="C0-OFF", order=0), _mk("x2", variant="C0-ON", order=1)]
    rep = A.paired_report(named, "C0-OFF", "C0-ON")
    assert rep["pair"] == ["C0-OFF", "C0-ON"] and rep["n_pairs"] == 1, rep


def t_instr():
    rep = A.instr_report([_instr("n1"), _instr("n2", root=None)])
    assert rep["n_cases"] == 2, rep
    f = rep["fields"]
    assert f["root_commit_count"]["n_values"] == 1 and f["root_commit_count"]["n_null"] == 1, f
    assert f["notify_sources"]["cluster_values"] == [3.0, 3.0], f
    assert f["commit_seq"]["values"] == [1.0, 1.0], f
    assert f["runId"]["n_values"] == 2, f
    # all-null instrument must report null reasons, never zeros
    empty = A.instr_report([_mk("n3")])
    assert empty["fields"]["root_commit_count"]["n_values"] == 0, empty
    assert empty["fields"]["root_commit_count"]["n_null"] == 1, empty


def t_variant_purity():
    """Observer ON/OFF must not be pooled: two observer modes -> two variant summaries."""
    cases = [_mk("o1", observer="off", variant="C0-OFF", order=0),
             _mk("o2", observer="on", variant="C0-ON", order=1, paint=210.0)]
    groups = A._variant_of(cases[0]), A._variant_of(cases[1])
    assert groups == ("C0-OFF", "C0-ON"), groups
    assert A._valid_sorted(cases, "C0-OFF")[0]["case"] == "o1"


def _expect_red(fn, msg):
    try:
        fn()
    except AssertionError:
        return
    raise AssertionError(msg)


def _must_be_true(val, msg):
    assert val is True, msg


def t_red_gate_nodes():
    _expect_red(lambda: _must_be_true(A.representative_tree_gate(9, 6)["ok"],
                                      "node_count<10 passed"),
                "node_count<10 must fail the gate")
    return {"red": True, "case": "node_count=9,label_count=6"}


def t_red_gate_labels():
    _expect_red(lambda: _must_be_true(A.representative_tree_gate(12, 1)["ok"],
                                      "label_count<2 passed"),
                "label_count<2 must fail the gate")
    return {"red": True, "case": "node_count=12,label_count=1"}


def t_green_gate_pass():
    return A.representative_tree_gate(12, 6)


def t_red_sidebar_missing():
    _expect_red(lambda: _must_be_true(
        A.existing_root_activation_verdict(False, False)["ok"], "sidebar missing passed"),
        "missing sidebar item must be BLOCKED")
    return {"red": True, "verdict": A.existing_root_activation_verdict(False, False)}


def t_red_activate_timeout():
    _expect_red(lambda: _must_be_true(
        A.existing_root_activation_verdict(True, True)["ok"], "timeout passed"),
        "missing activation witness must be BLOCKED")
    return {"red": True, "verdict": A.existing_root_activation_verdict(True, True)}


def t_green_activation():
    a = A.existing_root_activation_verdict(True, True, aria_selected="true")
    b = A.existing_root_activation_verdict(True, True, root_node_present=True)
    assert a["ok"] is True and b["ok"] is True, (a, b)
    return {"aside_selected": a, "cluster_root_node": b}


def t_red_new_mode_uses_root_id():
    _expect_red(lambda: _must_be_true(A.root_mode_decision("new", "sid")["existing"],
                                      "new used sid"),
                "root-mode new must ignore root-session-id")
    return {"red": True}


def t_green_new_mode_ignores_root_id():
    d = A.root_mode_decision("new", "sid")
    assert d["existing"] is False and d["ignored_root_session_id"] == "sid", d
    return d


def t_green_existing_requires_root_id():
    d = A.root_mode_decision("existing", "")
    assert d["existing"] is False and d["blocked"] == "root_session_id_required_for_existing", d
    return d


# ------------------------------------------------------------------ static checks
REQUIRED = {
    "probe_r166.py": ["--observer", "--paint-ind", "--instr", "--synthetic-postmo",
                      "Page.captureScreenshot", "onCommitFiberRoot", "dispatchEvent",
                      "INSTR_INSTALL", "capture_paint_baseline", "poll_paint_ind",
                      "after_ui", "--root-mode", "--root-session-id", "--cluster-fullscreen",
                      "data-cluster-fs-toggle", "root_session_not_in_sidebar",
                      "root_session_activate_timeout", "representative_tree_gate",
                      "activate_existing_root"],
    "run_r166.py": ["--observer", "--paint-ind", "--instr", "--synthetic-postmo",
                    "--paired-order", "--aggregate", "analysis", "API_PLUS1",
                    "dev-69", "8780", "23341",
                    "--root-mode", "--root-session-id", "--cluster-fullscreen",
                    "run_params"],
    "c3_metrics_r166.py": ["observer_off_paint_mark_not_read", "t_paint_ind",
                           "instrument_seq", "device_ordinal_not_product_seq"],
    "redfirst_r166.py": ["r166_analysis", "c3_metrics_r166"],
    "shared_infra_r166.py": ["shared_restart_forbidden"],
}
FORBIDDEN = {
    "run_r166.py": ["r16_5\\arms", "dev-68"],
    "shared_infra_r166.py": ["def start():", "def stop():"],
}


def t_static():
    for fn, tokens in REQUIRED.items():
        p = os.path.join(HERE, fn)
        assert os.path.isfile(p), "missing harness file: " + fn
        txt = open(p, encoding="utf-8").read()
        for tok in tokens:
            assert tok in txt, "%s missing required token %r" % (fn, tok)
    for fn, tokens in FORBIDDEN.items():
        txt = open(os.path.join(HERE, fn), encoding="utf-8").read()
        for tok in tokens:
            assert tok not in txt, "%s contains forbidden token %r" % (fn, tok)
    # default-OFF guards
    probe = open(os.path.join(HERE, "probe_r166.py"), encoding="utf-8").read()
    assert 'choices=["off", "on"], default="off"' in probe, "observer/paint default must be off"
    # every module compiles
    for fn in ("probe_r166.py", "run_r166.py", "c3_metrics_r166.py", "redfirst_r166.py",
               "r166_analysis.py", "shared_infra_r166.py", "kernel_launcher_r166.py",
               "launch_dev69_r166.py", "provision_arm_r166.py", "trace_sidecar_r166.py"):
        py_compile.compile(os.path.join(HERE, fn), doraise=True)


def run_all():
    checks = [
        _check("identity_ok_and_fail", t_identity),
        _check("strata_grouping_and_null_means", t_strata),
        _check("paint_ratio_15ms_5pct_90pct", t_paint_ratio),
        _check("observer_gate_15ms", t_observer_gate),
        _check("paired_occurrence_pairing", t_paired),
        _check("instr_summary_null_contract", t_instr),
        _check("variant_purity_off_on", t_variant_purity),
        _check("RED_rep_gate_node_count_low", t_red_gate_nodes),
        _check("RED_rep_gate_label_count_low", t_red_gate_labels),
        _check("GREEN_rep_gate_pass", t_green_gate_pass),
        _check("RED_root_session_not_in_sidebar", t_red_sidebar_missing),
        _check("RED_root_session_activate_timeout", t_red_activate_timeout),
        _check("GREEN_existing_root_activation", t_green_activation),
        _check("RED_new_mode_uses_root_session_id", t_red_new_mode_uses_root_id),
        _check("GREEN_new_mode_ignores_root_session_id", t_green_new_mode_ignores_root_id),
        _check("GREEN_existing_requires_root_session_id", t_green_existing_requires_root_id),
        _check("static_tokens_and_default_off", t_static),
    ]
    return {"ok": all(c["ok"] for c in checks), "checks": checks,
            "harness": HERE, "note": "pure python; no dev / bridge / kernel was spawned"}


if __name__ == "__main__":
    res = run_all()
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    raise SystemExit(0 if res.get("ok") else 1)
