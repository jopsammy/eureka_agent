# -*- coding: utf-8 -*-
"""Compact view of every smoke stop_pilot.json (root DOM evidence + attribution fields)."""
import glob
import json
import os

ROOT = r"D:\eureka_agent"
S = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122", "runs", "ORACLE_SMOKE")
files = sorted(glob.glob(os.path.join(S, "**", "stop_pilot.json"), recursive=True))
rows = []
for p in files:
    try:
        j = json.load(open(p, encoding="utf-8-sig"))
    except Exception:
        continue
    pause = j.get("pause") or {}
    term = (j.get("terminal") or {})
    ev = (term.get("events") or [{}])[0] if term.get("events") else {}
    rows.append({
        "case_id": j.get("case_id"), "verdict": j.get("verdict"), "reason": j.get("reason"),
        "trusted_n": pause.get("trusted_n"),
        "inAnchor": (pause.get("hit") or {}).get("inAnchor"),
        "dom_click": pause.get("dom_click_used"),
        "t_ui": j.get("t_ui"), "t_ui_basis": j.get("t_ui_basis"),
        "root_dom_no_flip": j.get("root_dom_no_flip"),
        "root_state_pause": (j.get("root_dom_at_pause") or {}).get("state"),
        "root_state_end": (j.get("root_dom_at_end") or {}).get("state"),
        "root_activity_end": (j.get("root_dom_at_end") or {}).get("activity"),
        "root_run_id_pause": (j.get("root_dom_at_pause") or {}).get("run_id"),
        "root_run_id_end": (j.get("root_dom_at_end") or {}).get("run_id"),
        "nodes_pause": (j.get("root_dom_at_pause") or {}).get("nodes"),
        "nodes_end": (j.get("root_dom_at_end") or {}).get("nodes"),
        "terminal_count": term.get("count"), "terminal_reason": ev.get("reason"),
        "terminal_interrupt_id": bool(ev.get("interrupt_id")),
        "install_to_stop_ms": j.get("observer_install_to_stop_ms"),
        "node_count_at_stop": j.get("node_count_at_stop"),
        "max_node": (j.get("poll_trace_summary") or {}).get("max_node"),
        "D_total": j.get("D_total"),
        "file": os.path.relpath(p, ROOT).replace("\\", "/"),
    })
out = os.path.join(S, "SMOKE_ATTRIBUTION.json")
with open(out, "w", encoding="utf-8") as fh:
    json.dump(rows, fh, ensure_ascii=False, indent=1)
for r in rows:
    print("%-18s %-12s %-26s tui=%-6s state %s->%s runid %s->%s nodes %s->%s term=%s/%s" % (
        r["case_id"], r["verdict"], r["reason"], r["t_ui"],
        r["root_state_pause"], r["root_state_end"],
        (r["root_run_id_pause"] or "-")[-12:], (r["root_run_id_end"] or "-")[-12:],
        r["nodes_pause"], r["nodes_end"], r["terminal_count"], r["terminal_reason"]))
print("out:", out)
