# -*- coding: utf-8 -*-
"""R15.5f RUN4 A/B analysis (camera bailout OFF vs ON). Data only, no product verdict.

Reads ONLY test_reports/r15_5f/arms/clean/{out,cases}/**. Writes:
  * arms/clean/cases/<cNN>/r155f_seg.json  (verbatim sample.r155f_seg)
  * analysis/run4_ab.json                  (structured A/B + instrument self-check)
  * analysis/run4_ab.md                    (human table)

Scope: RUN4 batches only (explicit case ids). Pre-existing stale cases (c07-c15) are NOT used.

Red-first thresholds reuse the frozen R15.5c judge (redfirst_r155c.judge_clean):
  baseline RED criterion  = D_DOM p50 > 100
  experimental GREEN       = D_DOM p50 <= 100
This script only reports whether each arm crosses 100; it does not decide product red/green.
"""
from __future__ import annotations

import json
import math
import os
import sys
import time

ROOT = r"D:\eureka_agent"
BASE = os.path.join(ROOT, "test_reports", "r15_5f")
ARMS = os.path.join(BASE, "arms", "clean")
OUT = os.path.join(ARMS, "out")
CASES = os.path.join(ARMS, "cases")
ANA = os.path.join(BASE, "analysis")

# RUN4 batches actually executed in this round (explicit; stale c07-c15 excluded)
OFF_CASES = ["c01", "c02", "c03", "c16", "c17", "c18"]
ON_CASES = ["c04", "c05", "c06", "c19", "c20", "c21", "c22", "c23", "c24", "c25", "c26", "c27"]

METRICS = ("D_DOM", "D_total", "A_main", "B_render", "D_commit")


def lj(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return default


def wj(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1, default=str)


def num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def percentile(values, q):
    vs = sorted(float(v) for v in values if num(v) is not None)
    n = len(vs)
    if n == 0:
        return None
    if n == 1:
        return round(vs[0], 1)
    k = (n - 1) * (float(q) / 100.0)
    lo = int(math.floor(k))
    hi = min(lo + 1, n - 1)
    return round(vs[lo] + (vs[hi] - vs[lo]) * (k - lo), 1)


def mean(values):
    vs = [float(v) for v in values if num(v) is not None]
    return round(sum(vs) / len(vs), 1) if vs else None


def rel_diff(on, off):
    if num(on) is None or num(off) in (None, 0):
        return None
    return round((float(on) - float(off)) / float(off) * 100.0, 1)


def ui_to_paint(sample):
    """paint mark (product f02Mark('paint'), 2 rAF after commit) minus t_ui."""
    t_ui = num(sample.get("t_ui"))
    cid = sample.get("child_cherry")
    slot = (sample.get("marks") or {}).get("paint")
    pv = None
    if isinstance(slot, dict) and cid:
        pv = num(slot.get(cid))
    if t_ui is None or pv is None:
        return None, {"t_ui": t_ui, "paint": pv, "child_cherry": cid,
                      "null_reason": "missing_paint_or_t_ui" if pv is None else "missing_t_ui"}
    return round(pv - t_ui, 1), {"t_ui": t_ui, "paint": pv, "child_cherry": cid}


def seg_selfcheck(timeline):
    """Instrument self-check (seg) for one sample."""
    inst = (timeline or {}).get("r155f_seg_install") or {}
    s = ((timeline or {}).get("samples") or [{}])[0]
    seg = s.get("r155f_seg") or {}
    wraps = inst.get("wraps") or []
    errors = inst.get("errors") or []
    counts = seg.get("counts") or {}
    checks = {
        "present": bool(seg.get("present") is True),
        "install_ok": bool(inst.get("ok") is True),
        "wraps_setAttr": "Element.setAttribute" in wraps,
        "wraps_rmAttr": "Element.removeAttribute" in wraps,
        "errors_no_MutationObserver": (not any("MutationObserver" in str(e) for e in errors)),
        "counts_attrs_gt0": (num(counts.get("attrs")) or 0) > 0,
    }
    checks["ok"] = all(checks.values())
    return {"checks": checks, "ok": checks["ok"], "wraps_n": len(wraps), "errors": errors,
            "counts_attrs": counts.get("attrs"), "counts": counts}


def arm_state(timeline):
    """Classify the arm actually applied from arm_injection.readback."""
    ai = (timeline or {}).get("arm_injection") or {}
    rb = ai.get("readback") or None
    bail = None
    has_bail = False
    if isinstance(rb, dict):
        has_bail = "__eureka_camera_bailout" in rb
        bail = rb.get("__eureka_camera_bailout")
    return {"requested": ai.get("requested"), "rejected": ai.get("rejected"),
            "readback": rb, "bailout_present": has_bail, "bailout_value": bail,
            "error": (timeline or {}).get("arm_injection_error")}


def expected_arm(arm, st):
    """OFF arm wants bailout absent or False; ON arm wants exactly True."""
    if st["error"] or st["readback"] is None:
        return False, "arm_readback_missing"
    if arm == "OFF":
        if st["bailout_present"] and st["bailout_value"] is not False:
            return False, "off_arm_bailout_not_false:%r" % (st["bailout_value"],)
        return True, None
    # ON
    if not st["bailout_present"]:
        return False, "on_arm_bailout_absent"
    if st["bailout_value"] is not True:
        return False, "on_arm_bailout_not_true:%r" % (st["bailout_value"],)
    return True, None


def collect(cid, arm):
    cj = lj(os.path.join(CASES, cid, "case.json"), {}) or {}
    tl = lj(os.path.join(OUT, cid, "timeline.json"), {}) or {}
    f40 = cj.get("f40") or {}
    s = (tl.get("samples") or [{}])[0] if isinstance(tl.get("samples"), list) else {}
    st = arm_state(tl)
    seg = seg_selfcheck(tl)
    paints, paint_info = (None, None)
    if s:
        paints, paint_info = ui_to_paint(s)
    m = cj.get("metrics") or {}
    row = {
        "case": cid, "arm": arm,
        "runner_valid": bool(cj.get("valid")),
        "sample_status": cj.get("sample_status"),
        "sample_reason": cj.get("sample_reason"),
        "f40_status": f40.get("f40_status"),
        "f40_reason": f40.get("f40_reason"),
        "metrics": {k: num(m.get(k)) for k in METRICS},
        "ui_to_paint_ms": paints,
        "paint_info": paint_info,
        "arm_state": st,
        "seg_selfcheck": seg,
        "timeline_elapsed_s": tl.get("elapsed_s"),
        "seg_flag": tl.get("r155f_seg_flag"),
        "prof_flag": tl.get("r155f_prof_flag"),
    }
    # valid = runner valid AND f40 PASS AND arm applied AND seg instrument ok
    ok_arm, why_arm = expected_arm(arm, st)
    row["arm_applied"] = ok_arm
    row["arm_applied_reason"] = why_arm
    row["valid_for_ab"] = bool(cj.get("valid") and f40.get("f40_status") == "PASS"
                               and ok_arm and seg["ok"])
    # persist verbatim seg
    if s and s.get("r155f_seg") is not None:
        wj(os.path.join(CASES, cid, "r155f_seg.json"), s.get("r155f_seg"))
    return row


def summarize(rows):
    valid = [r for r in rows if r["valid_for_ab"]]
    out = {"attempted": len(rows), "valid": len(valid),
           "valid_cases": [r["case"] for r in valid],
           "invalid": [{"case": r["case"], "status": r["sample_status"],
                        "f40": r["f40_status"], "reason": r["sample_reason"],
                        "f40_reason": r["f40_reason"],
                        "arm_applied": r["arm_applied"],
                        "arm_reason": r["arm_applied_reason"],
                        "seg_ok": r["seg_selfcheck"]["ok"]}
                       for r in rows if not r["valid_for_ab"]],
           "per_case": [{k: r[k] for k in ("case", "metrics", "ui_to_paint_ms",
                                           "valid_for_ab", "sample_status")} for r in rows],
           "metrics": {}}
    for k in METRICS:
        vals = [r["metrics"][k] for r in valid if r["metrics"][k] is not None]
        out["metrics"][k] = {"values": vals, "n": len(vals),
                             "p50": percentile(vals, 50), "p95": percentile(vals, 95),
                             "mean": mean(vals),
                             "min": min(vals) if vals else None,
                             "max": max(vals) if vals else None}
    pv = [r["ui_to_paint_ms"] for r in valid if r["ui_to_paint_ms"] is not None]
    out["ui_to_paint"] = {"values": pv, "n": len(pv), "p50": percentile(pv, 50),
                          "mean": mean(pv)}
    return out


def main():
    off = [collect(c, "OFF") for c in OFF_CASES]
    on = [collect(c, "ON") for c in ON_CASES]
    so = summarize(off)
    sn = summarize(on)
    ab = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "offset": 66, "instance": "dev-66",
          "arms": {"OFF": so, "ON": sn},
          "off_cases": OFF_CASES, "on_cases": ON_CASES,
          "rows": {"OFF": off, "ON": on}}
    # A/B comparison table
    comp = {}
    for k in METRICS:
        comp[k] = {
            "OFF_values": so["metrics"][k]["values"], "ON_values": sn["metrics"][k]["values"],
            "OFF_p50": so["metrics"][k]["p50"], "ON_p50": sn["metrics"][k]["p50"],
            "OFF_mean": so["metrics"][k]["mean"], "ON_mean": sn["metrics"][k]["mean"],
            "p50_rel_diff_pct": rel_diff(sn["metrics"][k]["p50"], so["metrics"][k]["p50"]),
            "mean_rel_diff_pct": rel_diff(sn["metrics"][k]["mean"], so["metrics"][k]["mean"]),
            "OFF_n": so["metrics"][k]["n"], "ON_n": sn["metrics"][k]["n"],
        }
    ab["ab_table"] = comp
    # red/green threshold crossing (frozen judge semantics; report only)
    off_p50 = so["metrics"]["D_DOM"]["p50"]
    on_p50 = sn["metrics"]["D_DOM"]["p50"]
    ab["red_green"] = {
        "threshold_ms": 100.0,
        "baseline_RED_off_p50_gt100": (off_p50 is not None and off_p50 > 100.0),
        "baseline_RED_on_p50_gt100": (on_p50 is not None and on_p50 > 100.0),
        "experimental_GREEN_on_p50_le100": (on_p50 is not None and on_p50 <= 100.0),
        "OFF_D_DOM_p50": off_p50, "ON_D_DOM_p50": on_p50,
        "OFF_D_DOM_n": so["metrics"]["D_DOM"]["n"], "ON_D_DOM_n": sn["metrics"]["D_DOM"]["n"],
        "p50_diff_ms": (round(on_p50 - off_p50, 1)
                        if (on_p50 is not None and off_p50 is not None) else None),
    }
    wj(os.path.join(ANA, "run4_ab.json"), ab)
    print(json.dumps({"OFF": so["metrics"]["D_DOM"], "ON": sn["metrics"]["D_DOM"],
                      "OFF_valid": so["valid"], "ON_valid": sn["valid"],
                      "red_green": ab["red_green"]}, ensure_ascii=False, indent=1))
    return ab


if __name__ == "__main__":
    main()
