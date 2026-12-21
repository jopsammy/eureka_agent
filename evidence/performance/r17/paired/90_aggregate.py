# -*- coding: utf-8 -*-
"""Aggregate W3 paired/aux case JSONs (read-only helper; evidence-domain)."""
import glob
import json
import os

ROOT = r"D:\eureka_agent\test_reports\r17\paired"

rows = []
for d in sorted(glob.glob(os.path.join(ROOT, "w3-*"))):
    for name in ("paired_stop.json", "child_stop.json"):
        p = os.path.join(d, name)
        if not os.path.exists(p):
            continue
        j = json.load(open(p, encoding="utf-8"))
        inner = j.get("inner", j)
        evt = (inner.get("read") or {}).get("evt") or {}
        tgt = inner.get("child_stop_target")
        ingress = evt.get(tgt) if tgt else None
        row = {
            "dir": os.path.basename(d), "kind": name.split(".")[0],
            "case_id": j.get("case_id"), "c2": j.get("c2_state"),
            "order": j.get("order_index"), "mode": inner.get("mode"),
            "verdict": j.get("verdict") or inner.get("verdict"),
            "reason": j.get("reason") or inner.get("reason"),
            "node": inner.get("node_count_at_stop"),
            "label": inner.get("label_count_at_stop"),
            "busy_n": inner.get("busy_n_at_stop"),
            "t_stop": inner.get("t_stop"), "t_ui": inner.get("t_ui"),
            "D_total": inner.get("D_total"),
            "ingress": ingress,
            "D_ingress": (round(ingress - inner["t_stop"], 1)
                          if ingress and inner.get("t_stop") else None),
            "D_render_dom": (round(inner["t_ui"] - ingress, 1)
                             if ingress and inner.get("t_ui") else None),
            "terminal_count": (inner.get("terminal") or {}).get("count"),
            "selfcheck_ok": (inner.get("selfcheck") or {}).get("ok"),
            "polls": inner.get("polls"), "last": inner.get("last_poll"),
            "idle": inner.get("root_idle_status"),
        }
        rows.append(row)

print(json.dumps(rows, ensure_ascii=False, indent=1))
