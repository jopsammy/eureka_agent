# -*- coding: utf-8 -*-
"""One-off KEEPALIVE smoke analysis: per-case gate/keepalive/pause fields."""
import json
import os
import sys

RUN = os.path.join(r"D:\eureka_agent", "test_reports", "r17_rerun_v4_20261122",
                   "runs", sys.argv[1] if len(sys.argv) > 1 else "R17_KEEPALIVE_SMOKE8")

samples = []
with open(os.path.join(RUN, "samples.jsonl"), "r", encoding="utf-8") as fh:
    for line in fh:
        line = line.strip()
        if line:
            samples.append(json.loads(line))

KEYS = ("verdict", "valid", "invalid_reason", "max_node", "max_label", "polls",
        "wall_actual_s", "D_total", "identity_ms", "identity_ok", "terminal_count",
        "terminal_reason", "root_keepalive_n", "root_keepalive_style",
        "root_busy_at_gate", "pause_present_first_seen_ms", "fs_exit_for_pause_reason")

rows = []
for s in samples:
    ev = s.get("evidence_path")
    rec = {}
    try:
        with open(ev, "r", encoding="utf-8-sig") as fh:
            rec = json.load(fh)
    except Exception as exc:  # noqa: BLE001
        rec = {"_err": "%s:%s" % (type(exc).__name__, exc)}
    pts = rec.get("poll_trace_summary") or {}
    gate = rec.get("gate") or {}
    row = {"case": s.get("case_id")}
    for k in KEYS:
        row[k] = s.get(k)
    row["rec_keepalive_n"] = rec.get("root_keepalive_n")
    row["rec_keepalive_style"] = rec.get("root_keepalive_style")
    row["rec_root_busy_at_gate"] = rec.get("root_busy_at_gate")
    row["rec_pause_first_ms"] = rec.get("pause_present_first_seen_ms")
    row["rec_pause_counts"] = rec.get("pause_probe_counts")
    row["pts_busy_polls"] = pts.get("busy_polls")
    row["pts_node10_busy"] = pts.get("polls_with_node_ge_10_and_busy")
    row["pts_label2"] = pts.get("polls_with_label_ge_2")
    row["gate_stable"] = rec.get("gate_stable_polls")
    row["gate_budget_s"] = rec.get("gate_budget_s")
    row["nudge_used"] = rec.get("fanout_nudge_used")
    row["gate_stop"] = rec.get("gate_stop")
    row["selfcheck"] = rec.get("selfcheck")
    row["terminal"] = rec.get("terminal")
    row["checks"] = {k: v for k, v in (rec.get("checks") or {}).items()
                     if k in ("pointer_real", "terminal_dom_flip", "same_round",
                              "identity", "t_ui_measured")}
    rows.append(row)

print(json.dumps(rows, ensure_ascii=False, indent=1))
