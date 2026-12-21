# -*- coding: utf-8 -*-
"""e6b · 核侧终局核验——父会话消息面 needle 复核 + 子会话全谱 + case4 计数复核（无 UI，纯核/DB）。"""
import json
import os
import sqlite3
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
CORE = "http://127.0.0.1:4096"
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = json.load(open(os.path.join(HERE, "e6b_b5_live_rounds.json"), encoding="utf-8"))
PK = BASE["parent_kernel"]
SID = BASE["session_create"]["to"]


def get(path, timeout=8):
    try:
        with urllib.request.urlopen(f"{CORE}{path}", timeout=timeout) as r:
            return json.loads(r.read())
    except Exception as e:  # noqa: BLE001
        return {"__err__": str(e)[:120]}


doc = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "pk": PK, "sid": SID}
msgs = get(f"/session/{PK}/message")
if isinstance(msgs, list):
    needles = {}
    roles = []
    for m in msgs:
        s = json.dumps(m, ensure_ascii=False)
        roles.append((m.get("info") or m).get("role") or (m.get("info") or m).get("type"))
        for n in range(1, 8):
            k = f"F19E6B-R{n}"
            if k in s:
                needles[k] = needles.get(k, 0) + 1
        if "统计" in s and "py" in s:
            needles.setdefault("F17污染轮(统计py)", 0)
            needles["F17污染轮(统计py)"] += 1
    doc["parent_msgs"] = {"n": len(msgs), "roles": roles, "needles": needles}
ss = get("/session")
kids = [s for s in ss if isinstance(ss, list) and s.get("parentID") == PK] if isinstance(ss, list) else []
kout = []
for k in kids:
    mm = get(f"/session/{k['id']}/message")
    last_len = 0
    if isinstance(mm, list):
        for m in reversed(mm):
            role = (m.get("info") or m).get("role") or (m.get("info") or m).get("type")
            if role == "assistant":
                last_len = len(json.dumps(m, ensure_ascii=False))
                break
    kout.append({"id": k["id"], "title": (k.get("title") or "")[:44],
                 "created": (k.get("time") or {}).get("created"),
                 "msgs": len(mm) if isinstance(mm, list) else None,
                 "last_assistant_len": last_len})
doc["children"] = kout
out = os.path.join(HERE, "e6b_kernel_final.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(doc, f, ensure_ascii=False, indent=1)
print(json.dumps(doc, ensure_ascii=False, indent=1)[:2400])
