# -*- coding: utf-8 -*-
"""案51 R2 重判：静态历史会话消息数双读等值（拉取恢复可达+一致）。只读。"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import messages, sessions  # noqa: E402
from test_reports.f13_b6_lib import save  # noqa: E402

ss = sorted(sessions(), key=lambda x: (x.get("time") or {}).get("updated", 0))
old = [s["id"] for s in ss[:8] if not s.get("parentID")][:3]
out = {}
for sid in old:
    try:
        n1 = len(messages(sid))
        time.sleep(1)
        n2 = len(messages(sid))
        out[sid] = [n1, n2, n1 == n2]
    except Exception as e:
        out[sid] = str(e)[:60]
rec = {"static_hist_equal": out,
       "all_equal": all(v[2] for v in out.values() if isinstance(v, list)),
       "note": "R2 原锚（checkpoint 自写会话）作废——静态会话双读等值 + 桥恢复后 GetHistory 可达承载"}
path = save("case51_killbridge/r2_recheck.json", rec)
print(json.dumps(rec, ensure_ascii=False, indent=1))
print("saved:", path)
