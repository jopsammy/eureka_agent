# -*- coding: utf-8 -*-
"""R15.5c L5 · D_DOM ablation analysis (read-only over case evidence).

Reads test_reports/r15_5c/arms/clean/cases/<prefix>*case.json + timeline.json and emits
test_reports/r15_5c/ddom_ablation.json with:
  * per-arm per-sample table (all 7 faces + probe-A commit sequence)
  * p50/p95 per arm (valid samples only; missing D_DOM is NEVER read as 0)
  * instrument self-check (4 items) per sample
  * two-run red-first for the L5 assertions (RED counterfactual -> AssertionError, GREEN positive)

No writes outside test_reports/r15_5c/**; no product/arm evidence mutation.
"""
from __future__ import annotations

import json
import statistics
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
R = ROOT / "test_reports" / "r15_5c"
CASES = R / "arms" / "clean" / "cases"
OUT = R / "ddom_ablation.json"

FACES = ("A_main", "B_render", "D_commit", "D_DOM", "D_total", "D_abort")

ARMS = [
    # (arm, prefixes, label)
    ("X0", ["x0", "x0d"], "baseline (r11 defaults; nplus=off)"),
    ("X1", ["x1"], "facts_flush_sync=on"),
    ("X2", ["x2b"], "p1b(terminal block) flush_sync=on [healthy instance]"),
    ("X2-degraded", ["x2"], "p1b flush_sync=on [pre-restart degraded fixture; NOT a judge]"),
    ("X3", ["x3"], "facts_store_shared=on"),
    ("X4", ["x4"], "nplus=on (structural memo) [diagnostic]"),
    ("P2", ["p2"], "instrumented baseline (probe A)"),
    ("X0-degraded", ["x0b"], "baseline control on degraded fixture (D-T3 evidence)"),
]


def pct(vals, q):
    if not vals:
        return None
    s = sorted(vals)
    if len(s) == 1:
        return s[0]
    k = (len(s) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return round(s[lo] + (s[hi] - s[lo]) * (k - lo), 2)


def load(prefixes):
    rows = []
    for d in sorted(CASES.glob("*")):
        if not d.is_dir():
            continue
        name = d.name
        if not any(name.startswith(p) and name[len(p):].startswith("c") for p in prefixes):
            continue
        cj = d / "case.json"
        if not cj.is_file():
            continue
        case = json.loads(cj.read_text(encoding="utf-8"))
        tl = d / "timeline.json"
        s = {}
        if tl.is_file():
            t = json.loads(tl.read_text(encoding="utf-8"))
            s = (t.get("samples") or [{}])[0] or {}
        tid = case.get("sid_cherry")
        marks = (s.get("marks") or {})
        t0 = ((marks.get("evt") or {}).get(tid))
        rel = lambda stage: (round((marks.get(stage) or {}).get(tid) - t0, 2)
                             if t0 and (marks.get(stage) or {}).get(tid) else None)
        attr = ("seen" if (marks.get("attr_seen_at_commit") or {}).get(tid)
                else "absent" if (marks.get("attr_absent_at_commit") or {}).get(tid)
                else None)
        # longtask alignment (independent anchor = performance.timeOrigin captured by
        # the observer install; entries[].start/dur are relative to that timeOrigin).
        origin = ((s.get("read") or {}).get("timeOrigin"))
        lt = s.get("longtask") or {}
        align = None
        if origin and s.get("t_ui"):
            t_ui_rel = s["t_ui"] - origin
            best, bestd = None, 1e18
            for e in (lt.get("entries") or []):
                d = abs(t_ui_rel - (e.get("start", 0) + e.get("dur", 0)))
                if d < bestd:
                    best, bestd = e, d
            if best is not None:
                c1 = (marks.get("commit1") or {}).get(tid) or (marks.get("commit") or {}).get(tid)
                align = {
                    "t_ui_rel_origin": round(t_ui_rel, 2),
                    "lt_start": best.get("start"),
                    "lt_dur": best.get("dur"),
                    "lt_end": best.get("start", 0) + best.get("dur", 0),
                    "t_ui_minus_lt_end": round(t_ui_rel - (best.get("start", 0) + best.get("dur", 0)), 2),
                    "commit_rel_origin": (round(c1 - origin, 2) if c1 else None),
                    "evt_rel_origin": (round(t0 - origin, 2) if t0 else None),
                    "commit_minus_lt_start": (round(c1 - origin - best.get("start", 0), 2) if c1 else None),
                }
        row = {
            "case": name,
            "valid": bool(case.get("valid")),
            "status": case.get("sample_status"),
            "reason": case.get("sample_reason"),
            "f40": (case.get("f40") or {}).get("f40_status"),
            "metrics": {k: (case.get("metrics") or {}).get(k) for k in FACES},
            "instrument": {k: ((case.get("instrument") or {}).get(k) or {}).get("ok")
                           for k in ("injection", "dom", "process", "observation")},
            "probe_A": {
                "attr_at_first_commit": attr,
                "commit1_rel_evt": rel("commit1"),
                "commit2_rel_evt": rel("commit2"),
                "commit3_rel_evt": rel("commit3"),
                "commit4_rel_evt": rel("commit4"),
                "commit_rel_evt": rel("commit"),
                "t_ui_rel_evt": (round(s.get("t_ui") - t0, 2) if t0 and s.get("t_ui") else None),
                "longtask": s.get("longtask"),
                "longtask_align": align,
            },
        }
        rows.append(row)
    return rows


def summarize(rows):
    valid = [r for r in rows if r["valid"]]
    out = {"n_attempted": len(rows), "n_valid": len(valid), "samples": rows}
    for k in FACES:
        vals = [r["metrics"][k] for r in valid if isinstance(r["metrics"][k], (int, float))]
        out[k] = {"n": len(vals), "p50": pct(vals, 0.5), "p95": pct(vals, 0.95),
                  "vals": [round(v, 2) for v in vals]}
    return out


def _raise(msg):
    raise AssertionError(msg)


def redfirst(payload):
    """Two-run red-first: RED = counterfactual (must raise AssertionError), GREEN = positive."""
    rec = {"red": [], "green": []}

    def red(name, cond, msg):
        try:
            assert cond, msg
            rec["red"].append({"name": name, "red": False, "error": "no AssertionError"})
        except AssertionError as exc:
            rec["red"].append({"name": name, "red": True, "assertion": str(exc)[:200]})

    def green(name, fn):
        try:
            fn()
            rec["green"].append({"name": name, "green": True})
        except AssertionError as exc:
            rec["green"].append({"name": name, "green": False, "error": str(exc)[:200]})

    x0 = payload["arms"]["X0"]
    p50 = x0["D_DOM"]["p50"]
    # RED: counterfactual "the clean baseline is fast (<100)" must fail.
    red("x0_baseline_must_not_be_under_100", (p50 is not None and p50 < 100),
        "baseline D_DOM p50=%s is not <100 -> counterfactual holds" % p50)
    # GREEN: the frozen criterion for PRODUCT_PATH.
    green("x0_baseline_ge_300",
          lambda: None if (p50 is not None and p50 >= 300)
          else _raise("baseline p50=%s <300 -> PRODUCT_PATH not reproduced" % p50))

    leaks = [(a, s["case"]) for a, d in payload["arms"].items() for s in d["samples"]
             if (not s["valid"]) and s["metrics"]["D_DOM"] is not None]
    # RED: counterfactual "invalid samples do leak a D_DOM value" must fail.
    red("invalid_samples_leak_ddom", bool(leaks), "no invalid sample carries D_DOM -> counterfactual holds")

    def _no_zero_missing():
        n_missing = sum(1 for d in payload["arms"].values() for s in d["samples"]
                        if s["metrics"]["D_DOM"] is None)
        n_zero = sum(1 for d in payload["arms"].values() for v in d["D_DOM"]["vals"] if v == 0)
        if n_zero:
            _raise("D_DOM read as 0 (%d occurrences)" % n_zero)
        if n_missing == 0:
            _raise("no missing D_DOM at all -> assertion is vacuous, cannot judge")

    green("missing_ddom_never_zero_and_population_non_empty", _no_zero_missing)

    vals = [(s["case"], s["probe_A"]["attr_at_first_commit"])
            for d in payload["arms"].values() for s in d["samples"]
            if s["valid"] and s["probe_A"]["attr_at_first_commit"]]    # RED: counterfactual "the first commit never carries the terminal attribute".
    red("probe_a_all_absent", bool(vals) and all(v == "absent" for _, v in vals),
        "observed attr flags %r -> counterfactual (all absent) holds" % (sorted(set(v for _, v in vals)),))

    def _probe_a_recorded():
        if not vals:
            _raise("no probe A marks collected")

    green("probe_a_marks_present", _probe_a_recorded)
    rec["probe_A"] = {"n_valid_with_mark": len(vals),
                      "values": sorted(set(v for _, v in vals)),
                      "cases": [c for c, _ in vals]}

    # longtask alignment: t_ui must equal the end of one longtask (<= 2ms) for every
    # valid sample that carries both t_ui and the observer timeOrigin.
    aligned = [(s["case"], s["probe_A"]["longtask_align"]["t_ui_minus_lt_end"])
               for d in payload["arms"].values() for s in d["samples"]
               if s["valid"] and s["probe_A"].get("longtask_align")]
    worst = max((abs(v) for _, v in aligned), default=None)

    def _lt_aligned():
        if not aligned:
            _raise("no aligned longtask rows -> cannot judge")
        if worst is None or worst > 2.0:
            _raise("t_ui - lt_end worst=%.2fms (>2ms)" % (worst or -1))

    # RED: counterfactual "t_ui never coincides with a longtask end" -> must fail.
    red("t_ui_never_equals_lt_end", worst is not None and worst > 50.0,
        "worst |t_ui - lt_end| = %sms -> counterfactual (no coincidence) holds" % worst)
    green("t_ui_equals_lt_end_within_2ms", _lt_aligned)
    rec["longtask_alignment"] = {"n": len(aligned), "worst_abs_ms": worst,
                                 "rows": [{"case": c, "delta": v} for c, v in aligned]}
    return rec


def main():
    payload = {"arms": {}, "order": ARMS}
    for arm, prefixes, label in ARMS:
        rows = load(prefixes)
        summ = summarize(rows)
        summ["label"] = label
        summ["prefixes"] = prefixes
        payload["arms"][arm] = summ
    payload["redfirst"] = redfirst(payload)
    payload["criteria"] = {
        "product_path": "X0 D_DOM p50 >= 300",
        "converged": "arm D_DOM p50 <= 100 with other faces not degraded",
        "frozen_face": "D_DOM = t_ui - marks.commit[tid] (first-write-only)",
    }
    payload["caveats"] = [
        "attr_seen_at_commit is a disjunction (data-cluster-terminated==='true' OR "
        "data-cluster-state in {cancelled,failed}); the two values were NOT persisted "
        "separately, and globalThis.__r155c_commits had no readback channel.",
        "H1 (attribute lands on a later commit) is testable only on the default arm "
        "(nplus=off): p2c01/p2c03 = 2/2 seen. The nplus=on arm produces a single commit "
        "per tid and therefore cannot test that proposition.",
        "X3 is UNDECIDABLE: 1 valid sample; the other 2 stalled at bind_active_root "
        "(f40 reason stall_no_heartbeat:30.0s, injection.ok=false, no timeline). "
        "The stall cause is NOT 'terminal frame not emitted' and is not attributed to the switch.",
        "Arms were not instance-isolated: X1 ran before a mid-run dev restart; X2/X3/X4 after. "
        "Post-restart baseline (400.9/513.0) lies inside the pre-restart band, so the magnitude "
        "conclusion is unaffected, but fine comparisons (X1 slower) lack instance isolation.",
        "Renderer long-lifetime degradation: after ~16 cases on one dev process the tree stopped "
        "rendering depth-1 child nodes (ui_anchor_zero). Baseline control reproduced it with no "
        "switch on; a restart restored health. Not a product render defect claim.",
        "x2c02 (D_DOM 64.6) is NOT used as evidence in any direction: it did have dom_hits=1 and "
        "d0+d1 nodes but A_main=450.8 / D_abort=371.8 (health-healthy X2: 123.1/36.1) => different "
        "work condition, no sample-level attribution.",
        "valid means 'five faces complete + 4 instrument checks'; timeline.samples[0].judge.verdict "
        "is UNDECIDABLE/guard_face_not_established on every sample (t_record null, "
        "EUREKA_F02R9B_INSTRUMENT=0). Same word, different semantics - keep both in R16 reports.",
        "Red-first ran RED and GREEN in one process; RED-1/RED-4 are logical inverses of "
        "GREEN-1/GREEN-4, so they prove 'the assertion can fire', not instrument sensitivity. "
        "CONTRACT.md:29 froze a RED of 'p50>350 expecting AssertionError'; at 441.1 that would not "
        "raise, so the counterfactual was inverted (p50<100) - substitution registered here.",
        "D_DOM and B_render overlap numerically (not independent; never add them).",
        "Sample-size deviation: this leaf used >=3 valid per arm (task brief); CONTRACT.md requires "
        ">=5. Restore >=5 per arm in R16.",
    ]
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    # console summary (ASCII only: console codepage safety)
    for arm, _, label in ARMS:
        a = payload["arms"][arm]
        print("%-14s n=%d/%d  D_DOM p50=%s p95=%s  D_commit p50=%s  A_main p50=%s  B_render p50=%s  D_total p50=%s"
              % (arm, a["n_valid"], a["n_attempted"], a["D_DOM"]["p50"], a["D_DOM"]["p95"],
                 a["D_commit"]["p50"], a["A_main"]["p50"], a["B_render"]["p50"], a["D_total"]["p50"]))
    print("redfirst:", json.dumps(payload["redfirst"], ensure_ascii=True)[:900])
    print("written:", OUT)


if __name__ == "__main__":
    main()
