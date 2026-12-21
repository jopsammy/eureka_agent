# -*- coding: utf-8 -*-
import io
import os
import sqlite3
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
db = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
c = sqlite3.connect(db)
sql = "SELECT id, updated_at FROM sessions WHERE agent_id=? ORDER BY updated_at DESC"
rows = c.execute(sql, ("agent_1786455138768_4d2dad0c",)).fetchall()
for i, (sid, ua) in enumerate(rows):
    if sid == "session_1790511177578_y9ic1nt3d":
        print("target rank =", i + 1, "of", len(rows), "| updated_at =", ua)
        break
else:
    print("target not found")
print("top3:", [(r[0][-16:], r[1]) for r in rows[:3]])
