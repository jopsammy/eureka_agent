# -*- coding: utf-8 -*-
"""f13 B5c 辅查：UI active 会话 → 核 agent_session_id 映射。"""
import sqlite3

CHERRY_SID = "session_1790141007255_ulhti3qwq"
con = sqlite3.connect(r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db")
rows = con.execute(
    "select id, name, agent_session_id, updated_at from sessions where id=?",
    (CHERRY_SID,)).fetchall()
for r in rows:
    print(r)
con.close()
