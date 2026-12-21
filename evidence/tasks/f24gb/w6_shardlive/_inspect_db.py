# -*- coding: utf-8 -*-
import sqlite3, os, json, sys

db = r"D:\eureka_agent\test_reports\instances\dev-47\userData\Data\agents.db"
out = {"db": db, "exists": os.path.isfile(db),
       "size": os.path.getsize(db) if os.path.isfile(db) else None}
if os.path.isfile(db):
    con = sqlite3.connect("file:%s?mode=ro" % db.replace("\\", "/"), uri=True)
    try:
        tabs = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        out["tables"] = tabs
        for t in tabs:
            cols = [r[1] for r in con.execute("PRAGMA table_info(%s)" % t)]
            if any("model" in c.lower() or "agent" in c.lower() or "assistant" in c.lower() for c in cols):
                out.setdefault("schema", {})[t] = cols
        # try common binding tables
        for t in ("assistants", "agents", "settings", "config", "preferences"):
            if t in tabs:
                cols = [r[1] for r in con.execute("PRAGMA table_info(%s)" % t)]
                rows = con.execute("SELECT * FROM %s LIMIT 20" % t).fetchall()
                out.setdefault("sample", {})[t] = {"cols": cols, "n": len(rows),
                                                   "rows": [[str(x)[:80] for x in r] for r in rows[:10]]}
    finally:
        con.close()
print(json.dumps(out, ensure_ascii=False, indent=1))
