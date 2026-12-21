# -*- coding: utf-8 -*-
"""Read-only: inspect truth DB tables + outbox (b7 egress) ordering for recent sessions."""
import json, sqlite3, io

DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
OUT = r"D:\eureka_agent\test_reports\final_reply_drop_20261209\run_20261209_2002\outbox_dump.txt"
uri = "file:" + DB.replace("\\", "/") + "?mode=ro"
con = sqlite3.connect(uri, uri=True, timeout=15)
con.row_factory = sqlite3.Row
cur = con.cursor()
buf = io.StringIO()
def p(*a): print(*a, file=buf)

p("=== tables ===")
for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
    p("  " + r['name'])

p("\n=== outbox schema ===")
for r in cur.execute("PRAGMA table_info(outbox)"):
    p("  " + json.dumps(dict(r), ensure_ascii=False))

p("\n=== outbox row count + recent ===")
try:
    n = cur.execute("SELECT COUNT(*) c FROM outbox").fetchone()['c']
    p(f"  total={n}")
    cols = [r['name'] for r in cur.execute("PRAGMA table_info(outbox)")]
    p("  cols=" + ",".join(cols))
    # dump last 40 rows by any seq-ish column
    for r in cur.execute("SELECT * FROM outbox ORDER BY rowid DESC LIMIT 8"):
        d = dict(r)
        for k in list(d):
            if isinstance(d[k], str) and len(d[k]) > 80:
                d[k] = f"<len={len(d[k])}> " + d[k][:60]
        p("  " + json.dumps(d, ensure_ascii=False)[:400])
except Exception as e:
    p("outbox err: " + repr(e))

con.close()
open(OUT,'w',encoding='utf-8').write(buf.getvalue())
print("WROTE", OUT)
