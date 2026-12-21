# -*- coding: utf-8 -*-
"""R15.5f RUN5 analysis: N++ lever arm `__eureka_r13_nplus=on` (seg-only, no prof).

Data only, no product verdict (leaf does not self-close). Reads ONLY
  test_reports/r15_5f/arms/clean/{out,cases}/c*  (RUN5 batches c01..c08)
  test_reports/r15_5f/analysis/run4_ab.json     (RUN4 OFF reference, archived)
Writes
  arms/clean/cases/<cNN>/r155f_seg.json  (verbatim sample.r155f_seg for RUN5 samples)
  analysis/run5_nplus.json
  analysis/run5_nplus.md

Comparison direction: RUN5 (nplus=ON) vs RUN4 OFF batch.
  * RUN5 and RUN4 are DIFFERENT batches on the same A_clean instance lineage
    (dev-66, offset 66) but NOT interleaved sample-by-sample.
  * => tagged `cross_batch (not paired)`. No paired test, no causal claim.

Frozen R15.5c judge (redfirst_r155c.judge_clean) reused for threshold reporting:
  D_DOM p50 <= 100  (GREEN)   /   D_DOM p50 > 100 (baseline RED)
  D_total p50 < 352.1 (contract G-D hard gate)
"""
from __future__ import annotations

import json
import math
import os
import time

ROOT = r"D:\eureka_agent"
BASE = os.path.join(ROOT, "test_reports", "r15_5f")
ARMS = os.path.join(BASE, "arms", "clean")
OUT = os.path.join(ARMS, "out")
CASES = os.path.join(ARMS, "cases")
ANA = os.path.join(BASE, "analysis")

# RUN5 batches actually executed in this round.
# instance #1 = batch A (c01-c04) + batch B (c05-c08); instance #2 = batch D/E (c09+).
INST1_CASES = ["c01", "c02", "c03", "c04", "c05", "c06", "c07", "c08"]
INST2_CASES = ["c09", "c10", "c11", "c12", "c13", "c14", "c15"]
INST3_CASES = ["c28", "c29", "c30", "c31", "c32", "c33"]
RUN5_CASES = INST1_CASES + INST2_CASES + INST3_CASES

INSTANCES = {
    "instance1": {"cases": INST1_CASES, "kernel_pid": 31636, "bridge_pid": 13768,
                  "dev_launcher_pid": 25836, "start_log": "run5_logs/start.out.log"},
    "instance2": {"cases": INST2_CASES, "kernel_pid": 25956, "bridge_pid": 23524,
                  "dev_launcher_pid": 25320, "start_log": "run5_logs/start2.out.log"},
    "instance3": {"cases": INST3_CASES, "kernel_pid": 23404, "bridge_pid": 22712,
                  "dev_launcher_pid": 37828, "start_log": "run5_logs/start3.out.log"},
}
# RUN4 OFF batch (archived reference; read back from run4_ab.json, literal fallback below)
RUN4_OFF_FALLBACK = {
    "cases": ["c02", "c03", "c17"],
    "values": {"D_DOM": [186.5, 132.2, 237.4]},
    "p50": {"D_DOM": 186.5},
    "mean": {"D_DOM": 185.4},
}

METRICS = ("D_DOM", "D_total", "A_main", "B_render", "D_commit")
ARM_KEY = "__eureka_r13_nplus"
D_DOM_GREEN_MS = 100.0
D_TOTAL_GATE_MS = 352.1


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


def rel_diff(cur, ref):
    if num(cur) is None or num(ref) in (None, 0):
        return None
    return round((float(cur) - float(ref)) / float(ref) * 100.0, 1)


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
    ai = (timeline or {}).get("arm_injection") or {}
    rb = ai.get("readback") or None
    present = isinstance(rb, dict) and (ARM_KEY in rb)
    value = rb.get(ARM_KEY) if isinstance(rb, dict) else None
    return {"requested": ai.get("requested"), "rejected": ai.get("rejected"),
            "readback": rb, "nplus_present": present, "nplus_value": value,
            "error": (timeline or {}).get("arm_injection_error")}


def expected_arm(st):
    """RUN5 arm wants readback.__eureka_r13_nplus === True."""
    if st.get("stale"):
        return False, "timeline_stale_pre_run5"
    if st["error"] or st["readback"] is None:
        return False, "arm_readback_missing"
    if not st["nplus_present"]:
        return False, "arm_not_applied(nplus_absent)"
    if st["nplus_value"] is not True:
        return False, "arm_not_applied(nplus=%r)" % (st["nplus_value"],)
    return True, None


def run5_start_epoch():
    """Derive RUN5 batch start from the freshest-signal source: RUN5 case.json mtimes.

    RUN4/RUN3 evidence is still physically present (only c01-c04 were overwritten), so a
    per-case timeline.json can be STALE when F40 STALLed before the probe wrote it
    (D-T4/D-T5). Stale = timeline mtime far older than this run's case.json mtime.
    """
    mts = []
    for c in RUN5_CASES:
        p = os.path.join(CASES, c, "case.json")
        if os.path.exists(p):
            mts.append(os.path.getmtime(p))
    return (min(mts) - 60.0) if mts else None


RUN5_START = run5_start_epoch()


def timeline_fresh(cid):
    tl = os.path.join(OUT, cid, "timeline.json")
    if not os.path.exists(tl) or RUN5_START is None:
        return None, (os.path.getmtime(tl) if os.path.exists(tl) else None)
    mt = os.path.getmtime(tl)
    return (mt >= RUN5_START), mt


def collect(cid):
    cj = lj(os.path.join(CASES, cid, "case.json"), {}) or {}
    fresh, tl_mtime = timeline_fresh(cid)
    tl = lj(os.path.join(OUT, cid, "timeline.json"), {}) or {}
    f40 = cj.get("f40") or {}
    s = (tl.get("samples") or [{}])[0] if isinstance(tl.get("samples"), list) else {}
    if fresh is False:
        # STALL/early-exit left a previous run's timeline.json in place: do NOT read it.
        tl = {}
        s = {}
        st = {"stale": True, "readback": None, "nplus_present": False,
              "nplus_value": None, "error": "timeline_stale_pre_run5"}
        seg = {"stale": True, "ok": None, "checks": None,
               "reason": "timeline_stale_pre_run5"}
    else:
        st = arm_state(tl)
        seg = seg_selfcheck(tl)
    paints, paint_info = (None, None)
    if s:
        paints, paint_info = ui_to_paint(s)
    m = cj.get("metrics") or {}
    ok_arm, why_arm = expected_arm(st)
    row = {
        "case": cid,
        "runner_valid": bool(cj.get("valid")),
        "sample_status": cj.get("sample_status"),
        "sample_reason": cj.get("sample_reason"),
        "f40_status": f40.get("f40_status"),
        "f40_reason": f40.get("f40_reason"),
        "metrics": {k: num(m.get(k)) for k in METRICS},
        "ui_to_paint_ms": paints,
        "paint_info": paint_info,
        "arm_state": st,
        "arm_applied": ok_arm,
        "arm_applied_reason": why_arm,
        "seg_selfcheck": seg,
        "seg_flag": tl.get("r155f_seg_flag"),
        "prof_flag": tl.get("r155f_prof_flag"),
        "timeline_elapsed_s": tl.get("elapsed_s"),
        "timeline_fresh": fresh,
        "timeline_mtime": tl_mtime,
    }
    row["valid_for_run5"] = bool(cj.get("valid") and f40.get("f40_status") == "PASS"
                                 and fresh is not False
                                 and ok_arm and seg.get("ok") is True)
    if s and s.get("r155f_seg") is not None:
        wj(os.path.join(CASES, cid, "r155f_seg.json"), s.get("r155f_seg"))
    return row


def summarize(rows):
    valid = [r for r in rows if r["valid_for_run5"]]
    out = {"attempted": len(rows), "valid": len(valid),
           "valid_cases": [r["case"] for r in valid],
           "invalid": [{"case": r["case"], "status": r["sample_status"],
                        "f40": r["f40_status"], "reason": r["sample_reason"],
                        "f40_reason": r["f40_reason"],
                        "timeline_fresh": r["timeline_fresh"],
                        "arm_applied": r["arm_applied"],
                        "arm_reason": r["arm_applied_reason"],
                        "seg_ok": r["seg_selfcheck"].get("ok"),
                        "seg_reason": r["seg_selfcheck"].get("reason")}
                       for r in rows if not r["valid_for_run5"]],
           "per_case": [{k: r[k] for k in ("case", "metrics", "ui_to_paint_ms",
                                           "arm_applied", "valid_for_run5",
                                           "timeline_fresh", "sample_status",
                                           "sample_reason")}
                        for r in rows],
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
                          "p95": percentile(pv, 95), "mean": mean(pv)}
    return out


def run4_off_reference():
    ref = lj(os.path.join(ANA, "run4_ab.json"), None)
    src = "analysis/run4_ab.json (RUN4 OFF batch; cross_batch reference)"
    if not ref:
        return {"source": "literal fallback (run4_ab.json missing)", "cross_batch": True,
                "paired": False, "cases": RUN4_OFF_FALLBACK["cases"],
                "metrics": {k: {"values": RUN4_OFF_FALLBACK["values"].get(k, []),
                                "p50": RUN4_OFF_FALLBACK["p50"].get(k),
                                "mean": RUN4_OFF_FALLBACK["mean"].get(k)}
                            for k in METRICS}}
    off = ((ref.get("arms") or {}).get("OFF") or {})
    mets = off.get("metrics") or {}
    out = {"source": src, "cross_batch": True, "paired": False,
           "cases": off.get("valid_cases") or ref.get("off_cases"),
           "metrics": {}}
    for k in METRICS:
        mm = mets.get(k) or {}
        out["metrics"][k] = {"values": mm.get("values") or [],
                             "p50": mm.get("p50"), "mean": mm.get("mean"),
                             "n": mm.get("n")}
    up = off.get("ui_to_paint") or {}
    out["ui_to_paint"] = {"values": up.get("values") or [], "p50": up.get("p50"),
                          "mean": up.get("mean"), "n": up.get("n")}
    return out


def build_comparison(r5, off):
    comp = {}
    for k in METRICS:
        a = r5["metrics"][k]
        b = off["metrics"][k]
        comp[k] = {
            "RUN5_values": a["values"], "RUN5_p50": a["p50"], "RUN5_mean": a["mean"],
            "RUN5_n": a["n"],
            "RUN4_OFF_values": b["values"], "RUN4_OFF_p50": b["p50"],
            "RUN4_OFF_mean": b["mean"], "RUN4_OFF_n": b.get("n"),
            "p50_diff_ms": (round(a["p50"] - b["p50"], 1)
                            if (a["p50"] is not None and b["p50"] is not None) else None),
            "p50_rel_diff_pct": rel_diff(a["p50"], b["p50"]),
            "mean_diff_ms": (round(a["mean"] - b["mean"], 1)
                             if (a["mean"] is not None and b["mean"] is not None) else None),
            "mean_rel_diff_pct": rel_diff(a["mean"], b["mean"]),
            "comparison_type": "cross_batch (not paired)",
        }
    comp["t_ui_to_paint"] = {
        "RUN5_values": r5["ui_to_paint"]["values"], "RUN5_p50": r5["ui_to_paint"]["p50"],
        "RUN5_mean": r5["ui_to_paint"]["mean"],
        "RUN4_OFF_values": off["ui_to_paint"]["values"],
        "RUN4_OFF_p50": off["ui_to_paint"]["p50"],
        "RUN4_OFF_mean": off["ui_to_paint"]["mean"],
        "p50_diff_ms": (round(r5["ui_to_paint"]["p50"] - off["ui_to_paint"]["p50"], 1)
                        if (r5["ui_to_paint"]["p50"] is not None
                            and off["ui_to_paint"]["p50"] is not None) else None),
        "p50_rel_diff_pct": rel_diff(r5["ui_to_paint"]["p50"], off["ui_to_paint"]["p50"]),
        "comparison_type": "cross_batch (not paired)",
    }
    return comp


def build_criteria(r5):
    ddom = r5["metrics"]["D_DOM"]
    dtot = r5["metrics"]["D_total"]
    return {
        "D_DOM_p50_le_100": (ddom["p50"] is not None and ddom["p50"] <= D_DOM_GREEN_MS),
        "D_DOM_p50": ddom["p50"], "D_DOM_n": ddom["n"], "D_DOM_threshold_ms": D_DOM_GREEN_MS,
        "D_total_p50_lt_352.1": (dtot["p50"] is not None and dtot["p50"] < D_TOTAL_GATE_MS),
        "D_total_p50": dtot["p50"], "D_total_n": dtot["n"], "D_total_gate_ms": D_TOTAL_GATE_MS,
        "valid_ge_4": r5["valid"] >= 4,
    }


def main():
    inst_rows = {name: [collect(c) for c in spec["cases"]] for name, spec in INSTANCES.items()}
    inst_sum = {name: summarize(rows) for name, rows in inst_rows.items()}
    # Primary same-instance set = the instance that maximises valid count
    # (tie -> later instance). The >=4 valid gate is applied to THIS set only.
    ranked = sorted(inst_sum.items(), key=lambda kv: (kv[1]["valid"], kv[0] == "instance2"))
    primary_name, r5 = ranked[-1]
    off = run4_off_reference()
    comp = build_comparison(r5, off)
    criteria = build_criteria(r5)

    all_rows = [r for rows in inst_rows.values() for r in rows]
    combined = summarize(all_rows)  # mixing instances => reference only, NOT same-instance
    instances_used = [n for n, rows in inst_rows.items() if any(r["sample_status"] for r in rows)]

    out = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "offset": 66, "instance": "dev-66", "arm": "clean",
        "arm_switch": ARM_KEY + "=on", "seg_flag": "on", "prof_flag": "off",
        "same_instance": True,
        "instance_restarted": len(instances_used) > 1,
        "instances_used": instances_used,
        "primary_instance": primary_name,
        "primary_instance_spec": INSTANCES[primary_name],
        "run5_start_epoch": RUN5_START,
        "comparison": "RUN5 (nplus=on) vs RUN4 OFF batch",
        "comparison_type": "cross_batch (not paired)",
        "run5": r5,
        "instances": {name: dict(inst_sum[name], spec=INSTANCES[name],
                                 rows=inst_rows[name]) for name in INSTANCES},
        "combined_all_instances_reference_only": combined,
        "run4_off_reference": off,
        "side_by_side": comp,
        "criteria": criteria,
        "rows": all_rows,
        "notes": [
            "RUN5 and RUN4 are separate batches (not interleaved); cross_batch, no paired test.",
            "RUN5 valid = runner valid AND f40 PASS AND fresh timeline AND readback.__eureka_r13_nplus===true AND seg self-check ok.",
            "Instance was restarted once mid-run (deadline of batch C attempt hit a stopped instance); primary same-instance set = %s." % primary_name,
            "Persistence of RUN4 raw c01-c04 before RUN5 overwrite: analysis/run5_pre_backup/**.",
        ],
    }
    wj(os.path.join(ANA, "run5_nplus.json"), out)
    print(json.dumps({"primary_instance": primary_name,
                      "run5_valid": r5["valid"], "run5_cases": r5["valid_cases"],
                      "D_DOM": r5["metrics"]["D_DOM"], "D_total": r5["metrics"]["D_total"],
                      "criteria": criteria,
                      "per_instance": {n: {"valid": s["valid"], "valid_cases": s["valid_cases"]}
                                       for n, s in inst_sum.items()}},
                     ensure_ascii=False, indent=1))
    return out


if __name__ == "__main__":
    main()

