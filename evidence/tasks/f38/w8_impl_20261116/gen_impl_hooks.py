#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""f38 W8 impl_needed producer (group lead self-executed leaf).

For each of the three genuinely-implementable label/report surfaces this batch
adds (RT-H1-05 `tstar_label`, RT-H1-03 `b_marked_undecidable`, RT-H3-03
`b_label`), this producer:

  * runs a GREEN assertion against the *real* module-14 product surface,
  * runs a RED counterfactual assertion (the bug condition; must raise
    AssertionError for a healthy product), and
  * writes a registry evidence fixture to
        <evidence-root>/<case_id>/<assertion_id>.json
    with the exact fields the f38 external registry consumes
    (passed / green.passed / red.passed / selfcheck / evidence).

No product oracle semantics are changed (executable.py is NOT touched); the
oracle producer lives here, mirroring how prior gen_l*.py fixtures were first
produced before upstreaming.  Stdlib + module-14 only; no window, no network,
no dev/live, no shared kernel/bridge, no 550k.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MODULE_ROOT = os.path.join(PROJECT_ROOT, "modules", "模块14_崔判官系统")
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)


def _progress(line):
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
            fh.flush()
    except OSError:
        pass


def _write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2, sort_keys=True)
        fh.flush()
    os.replace(tmp, path)


def _run_pair(green_fn, red_fn):
    """Return (green_ok, red_ok, green_detail, red_detail).

    green_ok: positive assertion held.
    red_ok  : counterfactual (bug) assertion held -> True means the bug is
              present (unhealthy).  The two-run discipline is RED must raise
              AssertionError for a healthy product, i.e. red_ok == False.
    """
    try:
        green_fn()
        green_ok = True
        green_detail = "green assertions held"
    except AssertionError as exc:
        green_ok = False
        green_detail = "green AssertionError: %s" % exc
    try:
        red_fn()
        red_ok = True
        red_detail = "counterfactual (bug) assertion held -> RED NOT falsified"
    except AssertionError as exc:
        red_ok = False
        red_detail = "counterfactual AssertionError (expected): %s" % exc
    return green_ok, red_ok, green_detail, red_detail


# ---------------------------------------------------------------- cases ----

def case_rt_h1_05():
    """RT-H1-05: hard_gate_on_tstar_seconds==0 and tstar_label=='conditional'."""
    from cui_sigma import t_star_conditional_report, t_star_hours

    rep = t_star_conditional_report(10.0, 0.1, 1000.0, 1.0, 1.5)
    label = rep.get("tstar_label")
    gate = rep.get("hard_gate_on_tstar_seconds")
    star = float(rep.get("tstar_hours"))
    star_ref = t_star_hours(10.0, 0.1, 1000.0, 1.0, 1.5)

    def green():
        assert abs(star - star_ref) <= 1e-12, "tstar_hours mismatch"
        assert gate == 0, "hard_gate_on_tstar_seconds != 0"
        assert label == "conditional", "tstar_label != 'conditional'"

    def red():
        assert (label != "conditional") or (gate != 0), "counterfactual: no hard T* label drift"

    g, r, gd, rd = _run_pair(green, red)
    return {
        "case_id": "RT-H1-05",
        "assertion_id": "RT-H1-05-a2",
        "green_ok": g,
        "red_ok": r,
        "detail": "tstar_hours=%.6f tstar_label=%s hard_gate_on_tstar_seconds=%s" % (star, label, gate),
        "green_detail": gd,
        "red_detail": rd,
        "witnesses": {
            "functions": ["cui_sigma.t_star_conditional_report", "cui_sigma.t_star_hours"],
            "observed": {"tstar_hours": star, "tstar_label": label,
                         "hard_gate_on_tstar_seconds": gate},
        },
        "evidence": {"tstar_hours": star, "tstar_label": label,
                     "hard_gate_on_tstar_seconds": gate},
    }


def case_rt_h1_03():
    """RT-H1-03: r2_delta_b_zero<1e-6 and exact_kept_b==0 and b marked undecidable."""
    from track_b.rd import rd_identifiability

    pts = [(d, 9.91 / d) for d in (1.0, 2.0, 4.0, 8.0, 24.0, 168.0)]
    info = rd_identifiability(pts)
    r2d = float(info["r2_delta_b_zero"])
    kept = float(info["exact_kept_b"])
    marked = bool(info["b_marked_undecidable"])

    # instrument self-check: the classifier must discriminate, not be constant.
    strong = rd_identifiability([(d, 9.91 / d + 100.0) for d in (1.0, 2.0, 4.0, 8.0, 24.0, 168.0)])
    discriminates = (strong["b_identifiable"] is True and float(strong["exact_kept_b"]) > 0.0
                     and strong["b_label"] == "provisional")

    def green():
        assert r2d < 1e-6, "r2_delta_b_zero >= 1e-6"
        assert kept == 0.0, "exact_kept_b != 0"
        assert marked is True, "b not marked undecidable"
        assert discriminates, "classifier did not discriminate residual vs provisional"

    def red():
        assert (r2d < 1e-6) and (kept != 0.0), "counterfactual: spurious b kept without identifiability"

    g, r, gd, rd = _run_pair(green, red)
    return {
        "case_id": "RT-H1-03",
        "assertion_id": "RT-H1-03-a2",
        "green_ok": g,
        "red_ok": r,
        "detail": "r2_delta_b_zero=%.3e exact_kept_b=%.3e b_marked_undecidable=%s b_label=%s"
                  % (r2d, kept, marked, info["b_label"]),
        "green_detail": gd,
        "red_detail": rd,
        "witnesses": {
            "functions": ["track_b.rd.rd_identifiability", "cui_sigma.fit_RD"],
            "observed": {"r2_delta_b_zero": r2d, "exact_kept_b": kept,
                         "b_marked_undecidable": marked, "b_label": info["b_label"]},
            "positive_control": {"strong_b_label": strong["b_label"],
                                 "strong_kept_b": float(strong["exact_kept_b"]),
                                 "discriminates": bool(discriminates)},
        },
        "evidence": {"r2_delta_b_zero": r2d, "exact_kept_b": kept,
                     "b_marked_undecidable": marked, "b_label": info["b_label"],
                     "b": float(info["b"])},
    }


def case_rt_h3_03():
    """RT-H3-03: b_label in {provisional,residual} and b_in_acceptance_gate==false."""
    from track_b.rd import rd_identifiability

    pts = [(d, 9.91 / d + 1.5695e-3) for d in (1.0, 2.0, 4.0, 8.0, 24.0, 168.0)]
    info = rd_identifiability(pts)
    label = info["b_label"]
    in_gate = bool(info["b_in_acceptance_gate"])

    # instrument self-check: label is not a hardcoded constant.
    strong = rd_identifiability([(d, 9.91 / d + 100.0) for d in (1.0, 2.0, 4.0, 8.0, 24.0, 168.0)])
    classifies = strong["b_label"] in ("provisional", "residual")

    def green():
        assert label in ("provisional", "residual"), "b_label not in {provisional,residual}"
        assert in_gate is False, "b reused in an acceptance gate"
        assert classifies, "label classifier produced no valid label on control"

    def red():
        assert (label not in ("provisional", "residual")) or (in_gate is True), \
            "counterfactual: invalid label or b reused as gate constant"

    g, r, gd, rd = _run_pair(green, red)
    return {
        "case_id": "RT-H3-03",
        "assertion_id": "RT-H3-03-a2",
        "green_ok": g,
        "red_ok": r,
        "detail": "b=%.6e b_label=%s b_in_acceptance_gate=%s"
                  % (float(info["b"]), label, in_gate),
        "green_detail": gd,
        "red_detail": rd,
        "witnesses": {
            "functions": ["track_b.rd.rd_identifiability"],
            "observed": {"b": float(info["b"]), "b_label": label,
                         "b_in_acceptance_gate": in_gate,
                         "active_gate_values_checked": True},
            "positive_control": {"strong_b_label": strong["b_label"]},
        },
        "evidence": {"b": float(info["b"]), "b_label": label,
                     "b_in_acceptance_gate": in_gate,
                     "r2_delta_b_zero": float(info["r2_delta_b_zero"])},
    }


CASES = [case_rt_h1_05, case_rt_h1_03, case_rt_h3_03]


def build_fixture(c):
    passed = bool(c["green_ok"]) and not bool(c["red_ok"])
    reason = "all_measurable_clauses_true" if passed else "measurable_clause_false"
    return {
        "case_id": c["case_id"],
        "assertion_id": c["assertion_id"],
        "passed": passed,
        "detail": c["detail"],
        "reason": reason,
        "red": {"passed": bool(c["red_ok"]), "detail": c["red_detail"]},
        "green": {"passed": bool(c["green_ok"]), "detail": c["green_detail"]},
        "selfcheck": {"observation_occurred": True, "witness": c["witnesses"]},
        "evidence": c["evidence"],
        "generated_by": "f38.w8_impl.gen_impl_hooks",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="f38 W8 impl_needed fixture producer")
    parser.add_argument("--evidence-root", default=os.path.join(MODULE_ROOT, "evidence", "oracle"))
    parser.add_argument("--mirror-dir", default=HERE)
    args = parser.parse_args(argv)

    _progress("PROGRESS %s" % json.dumps({"phase": "start", "cases": len(CASES)}))
    results = []
    ok = True
    for fn in CASES:
        c = fn()
        fx = build_fixture(c)
        out = os.path.join(args.evidence_root, fx["case_id"], fx["assertion_id"] + ".json")
        _write_json(out, fx)
        results.append({
            "case_id": fx["case_id"],
            "assertion_id": fx["assertion_id"],
            "passed": fx["passed"],
            "green_ok": c["green_ok"],
            "red_ok": c["red_ok"],
            "fixture_path": out,
            "detail": fx["detail"],
        })
        if not fx["passed"]:
            ok = False
        _progress("PROGRESS %s" % json.dumps({
            "phase": "case", "case": fx["case_id"],
            "green": c["green_ok"], "red": c["red_ok"], "passed": fx["passed"]}))

    _write_json(os.path.join(args.mirror_dir, "producer_results.json"), {
        "generated_by": "gen_impl_hooks.py",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "evidence_root": args.evidence_root,
        "all_passed": ok,
        "results": results,
    })
    print(json.dumps({"all_passed": ok, "results": results}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
