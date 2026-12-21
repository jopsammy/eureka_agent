# -*- coding: utf-8 -*-
"""Read-only schema probe for opencode-dev.db (kernel truth source)."""
import json
import os
import sqlite3

DB = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=5)
print("=== tables ===")
for (n,) in c.execute("select name from sqlite_master where type='table' order by name"):
    print(n)
for t in ("session", "message", "part"):
    print("=== schema", t, "===")
    for row in c.execute("pragma table_info(%s)" % t):
        print(row)
print("=== last sessions ===")
for r in c.execute("select id, parent_id, agent, model, time_created, time_updated from session order by time_created desc limit 5"):
    print(r)
print("=== last messages ===")
for r in c.execute("select id, session_id, time_created, data from message order by time_created desc limit 3"):
    print(r[0], r[1], r[2], str(r[3])[:200])
print("=== last parts ===")
for r in c.execute("select id, message_id, session_id, time_created, data from part order by time_created desc limit 3"):
    print(r[0], r[1], r[2], r[3], str(r[4])[:220])
