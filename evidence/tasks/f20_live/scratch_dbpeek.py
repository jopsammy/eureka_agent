# -*- coding: utf-8 -*-
"""F20 R1 临检：核 DB 会话/权限表速览（只读）。"""
import json
import os
import sqlite3
import sys

sys.stdout.reconfigure(encoding="utf-8")
db = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
c = sqlite3.connect(db)

print("--- recent sessions (latest 14) ---")
try:
    rows = list(c.execute(
        "SELECT id, parent_id, title, time_created FROM session ORDER BY time_created DESC LIMIT 14"))
except Exception:
    rows = list(c.execute(
        "SELECT id, parentID, title, time_created FROM session ORDER BY time_created DESC LIMIT 14"))
for r in rows:
    print(r)

print("--- recent permission rows (latest 10) ---")
try:
    for r in c.execute("SELECT action, resource, time_created FROM permission ORDER BY time_created DESC LIMIT 10"):
        print(r)
except Exception as e:
    print("perm err:", e)

print("--- session columns ---")
for r in c.execute("PRAGMA table_info(session)"):
    print(r)
