# -*- coding: utf-8 -*-
"""Aggregate aux C0 (05_aux_stop_c2_r17) cases into a table."""
import glob
import json
import os

ROOT = r"D:\eureka_agent\test_reports\r17\paired"
rows = []
for p in sorted(glob.glob(os.path.join(ROOT, "w3-e*", "aux_stop.json"))):
    j = json.load(open(p, encoding="utf-8"))
    i = j.get("inner") or {}
    rows.append({
        "case": j.get("case_id"), "c2": j.get("c2_state"),
        "verdict": j.get("verdict"), "reason": j.get("reason"),
        "preboot_ok": (j.get("preboot") or {}).get("ok"),
        "inject_ok": (i.get("inject") or {}).get("ok"),
        "node": i.get("node_count_at_stop"), "label": i.get("label_count_at_stop"),
        "busy_n": i.get("busy_n_at_stop"), "root_busy": (i.get("last_poll") or {}).get("root_busy"),
        "t_stop": i.get("t_stop"), "t_ui": j.get("t_ui"), "D_total": j.get("D_total"),
        "target": j.get("terminated_node_id"), "depth": j.get("terminated_depth"),
        "terminal_count": (i.get("terminal") or {}).get("count"),
        "dom_flip": i.get("dom_flip"), "layout_hash": j.get("layout_hash"),
        "selfcheck_ok": (i.get("selfcheck") or {}).get("ok"),
        "kernel_warmup": j.get("kernel_warmup_codes"),
        "file": os.path.relpath(p, ROOT).replace("\\", "/"),
    })
json.dump(rows, open(os.path.join(ROOT, "cases_aux_c0.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print(json.dumps(rows, ensure_ascii=False, indent=1))
