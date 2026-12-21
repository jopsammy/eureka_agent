# -*- coding: utf-8 -*-
"""E51-b 第二轮：agents.db 会话/内核映射只读勘察（探针级，零写入）。"""
import sqlite3
import sys

db = sys.argv[1] if len(sys.argv) > 1 else r"d:\eureka_agent\test_reports\e51_userdata\Data_seed\agents.db"
con = sqlite3.connect(db)
cur = con.cursor()
print("--- tables ---")
for t in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
    print(t[0])
print("--- sessions columns ---")
for c in cur.execute("PRAGMA table_info(sessions)").fetchall():
    print(c)
print("--- sessions rows (recent 15) ---")
for r in cur.execute(
    "SELECT id, agent_id, agent_session_id, parent_session_id, updated_at FROM sessions ORDER BY updated_at DESC LIMIT 15"
).fetchall():
    print(r)
print("--- target session ---")
for r in cur.execute(
    "SELECT id, agent_id, agent_session_id, parent_session_id, updated_at FROM sessions WHERE id LIKE '%oy505msi7%'"
).fetchall():
    print(r)
cols = [c[1] for c in cur.execute("PRAGMA table_info(sessions)").fetchall()]
print("--- sessions cols ---", cols)
if "workspace_key" in cols:
    print("--- workspace_key dist ---")
    for r in cur.execute("SELECT workspace_key, COUNT(*) FROM sessions GROUP BY workspace_key").fetchall():
        print(r)
    print("--- target workspace_key ---")
    for r in cur.execute("SELECT id, workspace_key FROM sessions WHERE id LIKE '%oy505msi7%'").fetchall():
        print(r)
