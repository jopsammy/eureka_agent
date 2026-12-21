# -*- coding: utf-8 -*-
"""B6 案组 α 终态环境全绿自检（四端口+核 health+gate+桥进程确认+D-B6-C 修复后帧链活性抽测）。"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b6_lib import panel_snap, save  # noqa: E402
from test_reports.f13_b6a_lib import brg_checkpoint, core_health, port_pids, ports_green  # noqa: E402
from test_reports.f13_b6c_case45 import gate_fresh  # noqa: E402

rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
rec["ports_green"] = ports_green()
rec["core_health"] = core_health()
rec["checkpoint"] = brg_checkpoint()
rec["bridge_pids"] = port_pids(8770)
rec["core_pids"] = port_pids(4096)
rec["gate_fresh"] = gate_fresh()
s = panel_snap()
rec["panel"] = {k: s.get(k) for k in ("panelOpen", "treeRoots", "treeNodes", "gateLocked",
                                      "monacoReady", "timelineItems", "xtermTextLen")}
path = save("t_final_green/b6a_final.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1))
print("saved:", path)
