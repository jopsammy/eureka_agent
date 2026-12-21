# -*- coding: utf-8 -*-
"""f13 T7.5 / D9 r1 旁证：busy 窗内陌生会话 id 归因（账实一致核查）。
落盘 evidence/T75/d9_fix/stray_ids_probe.json
"""
import json
import os
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import sessions  # noqa: E402

EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T75\d9_fix"
STRAY = ["ses_f26fd94aeffeWnY1DAbjqXjul3", "ses_f26fd89beffeenoD9nD9N80ehP"]

out = {"t": time.strftime("%Y-%m-%d %H:%M:%S")}
lst = {s["id"]: s for s in sessions()}
out["stray"] = [
    {"id": i, "agent": (lst.get(i) or {}).get("agent"),
     "title": ((lst.get(i) or {}).get("title") or "")[:80],
     "parentID": (lst.get(i) or {}).get("parentID"),
     "created": ((lst.get(i) or {}).get("time") or {}).get("created"),
     "created_iso": time.strftime("%H:%M:%S", time.localtime(
         (((lst.get(i) or {}).get("time") or {}).get("created") or 0) / 1000)) if lst.get(i) else None,
     "in_core": i in lst}
    for i in STRAY]
p = os.path.join(EV, "stray_ids_probe.json")
with open(p, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
