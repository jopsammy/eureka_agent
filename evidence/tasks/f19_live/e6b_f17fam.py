# -*- coding: utf-8 -*-
"""e6b · f17_userdata agents.db 亲子谱 + 核可达性分类 + 目标父会话选定。"""
import json
import os
import sqlite3
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
CORE = "http://127.0.0.1:4096"
DB = r"D:\eureka_agent\test_reports\f17_userdata\Data\agents.db"


def kernel_msg_probe(kernel_id):
    try:
        with urllib.request.urlopen(f"{CORE}/session/{kernel_id}/message", timeout=6) as r:
            data = json.loads(r.read())
        msgs = data if isinstance(data, list) else (data.get("messages") or [])
        last_len = 0
        for m in reversed(msgs):
            role = (m.get("info") or m).get("role") or (m.get("info") or m).get("type")
            if role == "assistant":
                last_len = len(json.dumps(m, ensure_ascii=False))
                break
        return {"msg_count": len(msgs), "last_assistant_len": last_len}
    except urllib.error.HTTPError as e:
        return {"http": e.code}
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:80]}


c = sqlite3.connect(DB)
cols = [r[1] for r in c.execute("PRAGMA table_info(sessions)")]
print("cols:", cols)
rows = list(c.execute("SELECT id, parent_session_id, agent_session_id, agent_id, name, created_at, updated_at FROM sessions"))
c.close()
print("total rows:", len(rows))
by_id = {r[0]: r for r in rows}
children = [r for r in rows if r[1]]
print("children:", len(children))
# 今晚 20:00 后的子会话（epoch ms > 2026-10-05 20:00 = 1791201600000）
def _ms(v):
    try:
        return int(str(v).replace("-", "").replace(":", "").replace("T", " ")[:0] or 0) if False else int(float(v))
    except Exception:
        try:
            import datetime
            return int(datetime.datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp() * 1000)
        except Exception:
            return 0


recent = [r for r in children if _ms(r[5]) > 1791201600000]
print("recent children (>=20:00):", len(recent))
fams = {}
for r in recent:
    p = r[1]
    fams.setdefault(p, []).append(r)
for p, kids in sorted(fams.items(), key=lambda kv: -len(kv[1]))[:8]:
    prow = by_id.get(p)
    print()
    print("PARENT:", p, "name=", (prow[4] if prow else "?"), "kernel=", (prow[2] if prow else "?"),
          "agent_id=", (prow[3] if prow else "?"))
    for k in kids[:6]:
        probe = kernel_msg_probe(k[2]) if k[2] else {}
        if probe.get("http") == 404:
            cls = "404"
        elif probe.get("error"):
            cls = "err"
        elif probe.get("last_assistant_len", 0) > 40:
            cls = "succeeded-proxy"
        elif probe.get("msg_count"):
            cls = "reachable-weaktext"
        else:
            cls = "?"
        print("  child:", k[0][:40], "name=", (k[4] or "")[:36], "kernel=", (k[2] or "")[:22], "cls=", cls, probe)
