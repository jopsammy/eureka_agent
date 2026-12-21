# -*- coding: utf-8 -*-
"""E28 补采：三行 id 空间对照（round2 mirror 行 / 历史键非空具现行 / 父会话行）。"""
import json
import sqlite3
import sys

uri = "file:C:/Users/jopsa/AppData/Roaming/cherrystudioDev/Data/agents.db?mode=ro"
IDS = (
    "session_1790670300317_w7dkkxjhi",   # round2 键空组 mirror 行
    "session_1790659539109_h3xoybu5i",   # 历史键非空组 governance-child 具现行（13:25:39）
    "session_1790659421716_fafqcdc32",   # 父会话（真用户行）
)

con = sqlite3.connect(uri, uri=True, timeout=10)
try:
    cur = con.cursor()
    ph = ",".join("?" * len(IDS))
    cur.execute(
        f"SELECT id, agent_session_id, parent_session_id, source, configuration FROM sessions WHERE id IN ({ph})",
        IDS,
    )
    for r in cur.fetchall():
        print(json.dumps(r, ensure_ascii=False))
finally:
    con.close()
