# -*- coding: utf-8 -*-
"""KEEPALIVE smoke roll-up: per-class counts + mean/max wall + keepalive gate evidence."""
import json
import os
import statistics

BASE = os.path.join(r"D:\eureka_agent", "test_reports", "r17_rerun_v4_20261122", "runs")
RUNS = ["R17_KEEPALIVE_SMOKE8", "R17_KEEPALIVE_SMOKE8F"]


def load(run):
    rows = []
    with open(os.path.join(BASE, run, "samples.jsonl"), "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            s = json.loads(line)
            rec = {}
            try:
                with open(s.get("evidence_path"), "r", encoding="utf-8-sig") as rf:
                    rec = json.load(rf)
            except Exception:  # noqa: BLE001
                rec = {}
            rows.append({
                "case": s.get("case_id"),
                "valid": s.get("valid"),
                "cls": (None if s.get("valid") else (s.get("invalid_class") or s.get("invalid_reason"))),
                "reason": s.get("invalid_reason"),
                "wall": s.get("wall_actual_s"),
                "max_node": s.get("max_node"),
                "max_label": s.get("max_label"),
                "term": s.get("terminal_reason"),
                "root_busy_at_gate": rec.get("root_busy_at_gate"),
                "pause_first_ms": rec.get("pause_present_first_seen_ms"),
                "keep_n": rec.get("root_keepalive_n"),
                "kept_style": rec.get("root_keepalive_style"),
            })
    return rows


for run in RUNS:
    rows = load(run)
    v = [r for r in rows if r["valid"]]
    nat = [r for r in rows if r["reason"] == "natural_completion"]
    print("=" * 70)
    print(run, "attempts=%d valid=%d natural=%d" % (len(rows), len(v), len(nat)))
    print("  valid mean_wall=%.1fs" % (statistics.mean([r["wall"] for r in v]) if v else 0))
    by = {}
    for r in rows:
        if r["valid"]:
            continue
        k = r["cls"]
        by.setdefault(k, []).append(r)
    for k, rs in by.items():
        ws = [r["wall"] for r in rs if r["wall"]]
        print("  [%s] n=%d mean_wall=%.1fs walls=%s nodes=%s"
              % (k, len(rs), (statistics.mean(ws) if ws else 0),
                 [round(w, 1) for w in ws], [r["max_node"] for r in rs]))
    gate = [r for r in rows if r["root_busy_at_gate"] is True]
    print("  root_busy_at_gate=true: %d/%d" % (len(gate), len(rows)))
    pf = [r["pause_first_ms"] for r in rows if r["pause_first_ms"] is not None]
    if pf:
        print("  pause_first_seen_ms: min=%.0f median=%.0f max=%.0f"
              % (min(pf), statistics.median(pf), max(pf)))
    print("  keepalive: n=%s style=%s"
          % (sorted({r["keep_n"] for r in rows}), sorted({r["kept_style"] for r in rows})))
