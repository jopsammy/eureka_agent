# -*- coding: utf-8 -*-
import json
import sqlite3
import sys

DB = r"D:\eureka_agent\test_reports\r17\arms\clean\kernel-data-77\truth_eureka.db"
n = int(sys.argv[1]) if len(sys.argv) > 1 else 40
con = sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True)
tables = [r[0] for r in con.execute("select name from sqlite_master where type='table'")]
print("tables:", tables)
for t in ("event", "events", "session", "part", "message"):
    if t not in tables:
        continue
    try:
        rows = list(con.execute("select * from %s order by rowid desc limit %d" % (t, n)))
        cols = [d[0] for d in con.execute("select * from %s limit 0" % t).description]
        print("\n== %s (%d rows) cols=%s" % (t, len(rows), cols))
        for r in rows:
            d = dict(zip(cols, r))
            s = json.dumps(d, ensure_ascii=False, default=str)
            print(s[:400])
    except Exception as exc:  # noqa: BLE001
        print(t, "ERR", exc)
