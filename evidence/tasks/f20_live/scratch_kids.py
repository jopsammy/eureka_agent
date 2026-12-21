# -*- coding: utf-8 -*-
"""F20 R1 临检：核状态 + 指定父会话的子会话列表（只读）。"""
import json
import os
import sqlite3
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
core = "http://127.0.0.1:4096"
parent = sys.argv[1] if len(sys.argv) > 1 else "ses_ef57cffc1ffeoAo6f3c2cix9o2"

try:
    smap = json.loads(urllib.request.urlopen(f"{core}/session/status", timeout=8).read())
    print("busy map:", json.dumps(smap, ensure_ascii=False)[:600])
except Exception as e:
    print("status ERR", e)

db = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
c = sqlite3.connect(db)
print(f"--- children of {parent} ---")
for r in c.execute("SELECT id, title, time_created FROM session WHERE parent_id=? ORDER BY time_created", (parent,)):
    print(r)
print("--- latest 10 sessions ---")
for r in c.execute("SELECT id, parent_id, title, time_created FROM session ORDER BY time_created DESC LIMIT 10"):
    print(r)
