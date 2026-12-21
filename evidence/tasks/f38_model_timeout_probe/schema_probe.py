import os
import sqlite3

DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
con = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)
con.row_factory = sqlite3.Row
tables = [r["name"] for r in con.execute(
    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
print("TABLES:", tables)
for t in tables:
    cols = [(r["name"], r["type"]) for r in con.execute("PRAGMA table_info(%s)" % t)]
    print("-", t, cols)
    try:
        n = con.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0]
        print("  rows:", n)
    except Exception as exc:  # noqa: BLE001
        print("  count failed:", exc)
con.close()
