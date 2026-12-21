# -*- coding: utf-8 -*-
"""F20 R1 临检：cherry agents.db 映射速查（只读）。"""
import os
import sqlite3
import sys

sys.stdout.reconfigure(encoding="utf-8")
db = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
c = sqlite3.connect(db)
sid = sys.argv[1] if len(sys.argv) > 1 else "session_1791177704048_twdv2p9wd"
cols = [r[1] for r in c.execute("PRAGMA table_info(sessions)")]
print("columns:", cols)
sel = "id, agent_session_id, created_at"
row = c.execute(f"SELECT {sel} FROM sessions WHERE id=?", (sid,)).fetchone()
print("target row:", row)
print("--- latest 8 sessions ---")
for r in c.execute(f"SELECT {sel} FROM sessions ORDER BY created_at DESC LIMIT 8"):
    print(r)
