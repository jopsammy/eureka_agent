# -*- coding: utf-8 -*-
"""R17-CLEAN3 aggregate: valid-only D_total decomposition + gate-hit accounting.

Read-only over test_reports/r17_clean3/measure/**; writes ANALYSIS.json next to it.
Four-value discipline: an invalid sample is never counted in the denominator; a
BLOCKED round is never reported as product red/green.
"""
from __future__ import annotations

import json
import os

ROOT = r"D:\eureka_agent"
MEASURE = os.path.join(ROOT, "test_reports", "r17_clean3", "measure")
JSONL = os.path.join(MEASURE, "samples_clean3.jsonl")
OUT = os.path.join(MEASURE, "ANALYSIS.json")


def _pct(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * p
    lo = int(k)
    hi = min(lo + 1, len(xs) - 1)
    return round(xs[lo] + (xs[hi] - xs[lo]) * (k - lo), 1)


def _stats(vals):
    xs = [round(float(v), 1) for v in vals if isinstance(v, (int, float)) and v == v]
    if not xs:
        return {"n": 0}
    return {"n": len(xs), "min": xs and min(xs), "p50": _pct(xs, 0.5),
            "p95": _pct(xs, 0.95), "max": max(xs),
            "mean": round(sum(xs) / len(xs), 1)}


def _case_extra(case_id):
    p = os.path.join(MEASURE, "cases", case_id, "timing_decomp.json")
    try:
        with open(p, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def main() -> int:
    rows = []
    if os.path.isfile(JSONL):
        with open(JSONL, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        pass

    valid = [r for r in rows if r.get("valid")]
    invalid = [r for r in rows if not r.get("valid")]
    reasons = {}
    for r in invalid:
        k = str(r.get("inner_reason") or r.get("reason") or "unknown")
        reasons[k] = reasons.get(k, 0) + 1

    enriched = []
    for r in valid:
        ex = _case_extra(r["case_id"])
        inner = ex.get("inner") or {}
        flips = inner.get("dom_flip") or {}
        enriched.append({
            "case_id": r["case_id"], "ts": r.get("ts"),
            "gate": (ex.get("gate") or {}),
            "t_main": ex.get("t_main"), "t_ui_root": ex.get("t_ui_root"),
            "t_ui_first_nonroot": ex.get("t_ui_first_nonroot"),
            "A_main": r.get("A_main"), "B_render": r.get("B_render"),
            "D_total": r.get("D_total"), "D_commit": r.get("D_commit"),
            "D_DOM": r.get("D_DOM"),
            "identity": ((ex.get("metrics") or {}).get("identity") or {}),
            "terminal_count": (ex.get("target_terminal") or {}).get("count"),
            "dom_flip_root": flips.get("root"),
            "flip_count": flips.get("count"),
            "selfcheck_ok": (inner.get("selfcheck") or {}).get("ok"),
            "t_main_source": ex.get("t_main_source"),
            "t_ui_policy": ex.get("t_ui_policy"),
            "wall_s": ex.get("wall_actual_s"),
        })

    dt = [e["D_total"] for e in enriched]
    out = {
        "schema": "r17.clean3.analysis.v1",
        "target": {"n_valid": 21, "D_total_p50_lt_ms": 300},
        "attempted": len(rows),
        "valid": len(valid),
        "invalid": len(invalid),
        "gate_hit_rate": round(len(valid) / len(rows), 4) if rows else 0.0,
        "invalid_reasons": reasons,
        "arm": "C2 (product default ON; preboot-c2 none)",
        "D_total_stats": _stats(dt),
        "A_main_stats": _stats([e["A_main"] for e in enriched]),
        "B_render_stats": _stats([e["B_render"] for e in enriched]),
        "D_commit_stats": _stats([e["D_commit"] for e in enriched]),
        "D_DOM_stats": _stats([e["D_DOM"] for e in enriched]),
        "samples_valid": enriched,
        "n_ge_21": len(valid) >= 21,
        "kpi_verdict": (
            "PASS" if (len(valid) >= 21 and dt and _pct(dt, 0.5) < 300)
            else ("FAIL" if dt and _pct(dt, 0.5) >= 300 else "UNDECIDABLE")),
        "kpi_verdict_note": (
            "n_valid<21 -> n-gate NOT MET (BLOCKED gate_hit_rate); observed D_total "
            "for the valid sample(s) is reported as-is, never extrapolated."),
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps({k: out[k] for k in (
        "attempted", "valid", "invalid", "gate_hit_rate", "D_total_stats",
        "A_main_stats", "B_render_stats", "D_commit_stats", "D_DOM_stats",
        "kpi_verdict")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
