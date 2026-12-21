# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf FLIP55: per-case analysis for a smoke / n21 batch (read-only).

Reads runs/<batch>/samples.jsonl + each case's run/stop_pilot.json (evidence_path) and prints
the exact per-case fields the leaf contract asks for:
  nodes/label, root_busy@gate, pause@gate, t_ui, D_total, flip_wait_ms, flip_window_s,
  t_ui_basis, identity_ms/scope, terminal(count/reason), seconds, verdict/valid/class,
  plus the FLIP55 specials: flip_late_rescued (41s<t<=55s), dom_succeeded_vs_interrupted,
  tree_short, natural_completion.

`flip_late_rescued` falls back to the raw record when the sample predates the FLIP55 field.
Writes runs/<batch>/flip55_analysis.json and prints a compact table + totals.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = r"D:\eureka_agent"
V4 = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122")
FAST_PATH = os.path.join(ROOT, "test_reports", "r17", "_harness")
for _p in (FAST_PATH, os.path.join(V4, "_harness")):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def _read_json(path):
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def _rows(path):
    out = []
    try:
        with open(path, "r", encoding="utf-8") as fh:
            for ln in fh:
                ln = ln.strip()
                if ln:
                    try:
                        out.append(json.loads(ln))
                    except Exception:  # noqa: BLE001
                        pass
    except OSError:
        pass
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", required=True)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    out_root = os.path.join(V4, "runs", args.batch)
    samples = _rows(os.path.join(out_root, "samples.jsonl"))
    summary = _read_json(os.path.join(out_root, "SUMMARY.json")) or {}

    rows = []
    for s in samples:
        rec = _read_json(s.get("evidence_path")) or {}
        gate = (rec.get("gate") or {}) if isinstance(rec.get("gate"), dict) else {}
        pause = rec.get("pause") or {}
        flips = rec.get("flips") or {}
        first = rec.get("flip_first_observed_at_s")
        if first is None:
            # infer from flip_wait_ms only when a flip was actually recorded
            fw = rec.get("flip_wait_ms")
            if s.get("t_ui") is not None and isinstance(fw, (int, float)):
                first = round(float(fw) / 1000.0, 2)
        late = s.get("flip_late_rescued")
        if late is None and first is not None:
            try:
                late = bool(41.0 < float(first) <= 55.0)
            except (TypeError, ValueError):
                late = None
        dom_succ = s.get("dom_succeeded_vs_interrupted")
        if dom_succ is None:
            dom_succ = rec.get("dom_succeeded_vs_interrupted")
        if dom_succ is None:
            try:
                import stop_pilot_r17 as SP
                _tev0 = (((rec.get("terminal") or {}).get("events") or [{}])[0] or {})
                dom_succ = SP.dom_succeeded_vs_interrupted(
                    t_ui=rec.get("t_ui"), dom_end=rec.get("root_dom_at_end"),
                    timeline=rec.get("root_dom_timeline"),
                    terminal_reason=_tev0.get("reason"))
            except Exception:  # noqa: BLE001
                dom_succ = None
        tree_short = bool(s.get("tree_short")) or (
            str(s.get("invalid_reason") or "") == "tree_short_model")
        row = {
            "case_id": s.get("case_id"), "segment": s.get("segment"),
            "verdict": s.get("verdict"), "valid": s.get("valid"),
            "invalid_class": s.get("invalid_class"),
            "invalid_reason": s.get("invalid_reason"),
            "gate_class": rec.get("gate_class"), "gate_subreason": rec.get("gate_subreason"),
            "nodes": s.get("max_node"), "label": s.get("max_label"),
            "root_busy_at_gate": rec.get("root_busy_at_gate"),
            "pause_at_gate": rec.get("pause_present_at_gate"),
            "nodes_at_stop": rec.get("node_count_at_stop"),
            "t_ui": s.get("t_ui"), "D_total": s.get("D_total"),
            "t_ui_basis": s.get("t_ui_basis"),
            "flip_window_s": (s.get("flip_window_s")
                              if s.get("flip_window_s") is not None
                              else rec.get("flip_window_s")),
            "flip_wait_ms": (s.get("flip_wait_ms")
                             if s.get("flip_wait_ms") is not None
                             else rec.get("flip_wait_ms")),
            "flip_watch_budget_ms": (s.get("flip_watch_budget_ms")
                                     if s.get("flip_watch_budget_ms") is not None
                                     else rec.get("flip_watch_budget_ms")),
            "flip_first_observed_at_s": first,
            "flip_early_exit_reason": (s.get("flip_early_exit_reason")
                                       or rec.get("flip_early_exit_reason")),
            "flip_late_rescued": late,
            "dom_succeeded_vs_interrupted": dom_succ,
            "tree_short": tree_short,
            "natural_completion": bool(s.get("natural_completion")),
            "pre_stop_root_terminal_reason": s.get("pre_stop_root_terminal_reason"),
            "identity_ms": s.get("identity_ms"), "identity_scope": s.get("identity_scope"),
            "terminal_count": s.get("terminal_count"),
            "terminal_reason": s.get("terminal_reason"),
            "seconds": (s.get("wall_actual_s")
                        if s.get("wall_actual_s") is not None
                        else s.get("adapter_wall_actual_s")),
            "adapter_status": s.get("adapter_status"),
            "adapter_rc": s.get("adapter_rc"),
        }
        rows.append(row)

    valid = [r for r in rows if r.get("valid")]
    tot = {
        "batch": args.batch, "attempts": len(rows), "valid_n": len(valid),
        "natural_n": sum(1 for r in rows if r.get("natural_completion")),
        "tree_short_n": sum(1 for r in rows if r.get("tree_short")),
        "tree_short_rate": (round(sum(1 for r in rows if r.get("tree_short"))
                                  / float(len(rows)), 3) if rows else None),
        "flip_late_rescued_n": sum(1 for r in rows if r.get("flip_late_rescued") is True),
        "flip_late_rescued_cases": [r["case_id"] for r in rows
                                    if r.get("flip_late_rescued") is True],
        "dom_succeeded_vs_interrupted_n": sum(
            1 for r in rows if r.get("dom_succeeded_vs_interrupted") is True),
        "dom_succeeded_vs_interrupted_cases": [
            r["case_id"] for r in rows if r.get("dom_succeeded_vs_interrupted") is True],
        "flip_wait_ms_values": sorted(r["flip_wait_ms"] for r in rows
                                      if isinstance(r.get("flip_wait_ms"), (int, float))),
        "invalid_by_class": {},
        "summary_verdict": summary.get("verdict"),
    }
    for r in rows:
        if not r.get("valid"):
            c = r.get("invalid_class") or "unknown"
            tot["invalid_by_class"][c] = tot["invalid_by_class"].get(c, 0) + 1

    out = args.out or os.path.join(out_root, "flip55_analysis.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump({"totals": tot, "rows": rows}, fh, ensure_ascii=False, indent=1)

    print("batch=%s attempts=%d valid_n=%d natural=%d tree_short=%d(%.3f) late_rescued=%d "
          "dom_succ_vs_int=%d" % (args.batch, tot["attempts"], tot["valid_n"],
                                  tot["natural_n"], tot["tree_short_n"],
                                  tot["tree_short_rate"] or 0.0,
                                  tot["flip_late_rescued_n"],
                                  tot["dom_succeeded_vs_interrupted_n"]))
    for r in rows:
        print(json.dumps({k: r.get(k) for k in (
            "case_id", "nodes", "label", "root_busy_at_gate", "pause_at_gate", "t_ui",
            "D_total", "flip_wait_ms", "flip_window_s", "flip_first_observed_at_s",
            "flip_late_rescued", "dom_succeeded_vs_interrupted", "t_ui_basis",
            "identity_ms", "terminal_count", "terminal_reason", "seconds", "valid",
            "invalid_class", "tree_short", "natural_completion", "flip_early_exit_reason")},
            ensure_ascii=True))
    print("out=%s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
