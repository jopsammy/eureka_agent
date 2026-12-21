# -*- coding: utf-8 -*-
"""查询 agents.db 的会话/父子结构（只读，用于选活测目标会话）。"""
import os
import sqlite3

db = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
c = sqlite3.connect(db)
cols = [r[1] for r in c.execute("PRAGMA table_info(sessions)")]
print("cols:", cols)
print()
rows = c.execute(
    "SELECT id, agent_session_id, name, parent_session_id, updated_at "
    "FROM sessions ORDER BY updated_at DESC LIMIT 12").fetchall()
for r in rows:
    print(r)
print()
print("children per parent (top):")
q = ("SELECT parent_session_id, COUNT(*) FROM sessions "
     "WHERE parent_session_id IS NOT NULL AND parent_session_id != '' "
     "GROUP BY parent_session_id ORDER BY COUNT(*) DESC LIMIT 8")
for r in c.execute(q):
    print(r)
