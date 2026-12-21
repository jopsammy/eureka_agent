# -*- coding: utf-8 -*-
"""f13 B5c 辅查：agents.db 最近登记会话（UI 在场会话候选定位）。"""
import sqlite3

con = sqlite3.connect(r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db")
rows = con.execute(
    "select name, agent_session_id, updated_at from sessions "
    "where agent_session_id like 'ses_%' order by updated_at desc limit 14").fetchall()
for r in rows:
    print(r[2], r[1][:38], "|", (r[0] or "")[:44])
con.close()
