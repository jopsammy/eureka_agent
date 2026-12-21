# -*- coding: utf-8 -*-
"""W6 green 运行取证：从核 DB 找最近一次对 probe-targets/itest-target.txt 的
edit/write 动作（completed），独立复核新 ④a 断言路径真实发生。"""
from __future__ import annotations

import json
import os
import sqlite3

DB = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
c = sqlite3.connect(DB)
c.row_factory = sqlite3.Row

# part 表列名探测
cols = [r[1] for r in c.execute("PRAGMA table_info(part)")]
print("part cols:", cols)

rows = c.execute(
    "SELECT id, session_id, message_id, time_created, data FROM part "
    "ORDER BY time_created DESC LIMIT 4000"
).fetchall()

hits = []
for r in rows:
    try:
        d = json.loads(r["data"])
    except Exception:
        continue
    if d.get("type") != "tool":
        continue
    tool = d.get("tool")
    st = d.get("state") or {}
    inp = st.get("input") or {}
    fp = str(inp.get("filePath") or "")
    if "itest-target" not in fp:
        continue
    hits.append({
        "session_id": r["session_id"],
        "part_id": r["id"],
        "tool": tool,
        "status": st.get("status"),
        "filePath": fp,
        "time_created": r["time_created"],
    })

print("hits:", len(hits))
for h in hits[:10]:
    print(json.dumps(h, ensure_ascii=False))

# 对应会话创建时间
for h in hits[:3]:
    srow = c.execute("SELECT id, title, time_created FROM session WHERE id=?", (h["session_id"],)).fetchone()
    if srow:
        print("session:", dict(srow))
c.close()
