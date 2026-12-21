# -*- coding: utf-8 -*-
"""E2 临时探针：agents.db 会话树现状（只读）。"""
import os
import sqlite3
import sys

sys.stdout.reconfigure(encoding="utf-8")

db = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
c = sqlite3.connect(db)
cols = [r[1] for r in c.execute("PRAGMA table_info(sessions)")]
print("cols:", cols)
total = c.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
kids = c.execute("SELECT COUNT(*) FROM sessions WHERE parent_session_id IS NOT NULL AND parent_session_id!=''").fetchone()[0]
print("total sessions:", total, "child sessions:", kids)
print("--- recent 8")
for r in c.execute("SELECT id,parent_session_id,name,source,updated_at FROM sessions ORDER BY updated_at DESC LIMIT 8"):
    print(r)
print("--- parents with most children")
for r in c.execute("SELECT parent_session_id,COUNT(*) c FROM sessions WHERE parent_session_id IS NOT NULL AND parent_session_id!='' GROUP BY parent_session_id ORDER BY c DESC LIMIT 6"):
    print(r)
print("--- most recent child session's parent")
row = c.execute("SELECT parent_session_id FROM sessions WHERE parent_session_id IS NOT NULL AND parent_session_id!='' ORDER BY updated_at DESC LIMIT 1").fetchone()
if row:
    print("parent:", row[0], c.execute("SELECT id,name,updated_at FROM sessions WHERE id=?", (row[0],)).fetchone())
