import sqlite3, json, sys
db = sys.argv[1]
c = sqlite3.connect("file:%s?mode=ro" % db.replace("\\", "/"), uri=True)
cur = c.cursor()
tables = [r[0] for r in cur.execute("select name from sqlite_master where type='table'")]
print("tables", tables)
for t in tables:
    cols = [r[1] for r in cur.execute("PRAGMA table_info(%s)" % t)]
    if any(k in cols for k in ("aggregate_id", "session_id", "seq")):
        print("TABLE", t, cols)
        try:
            rows = cur.execute("select * from %s order by aggregate_id,seq" % t).fetchall()
        except Exception as e:
            print("  err", e); continue
        for r in rows:
            d = dict(zip(cols, r))
            dv = d.get("data")
            if dv is not None and len(str(dv)) > 300:
                dv = str(dv)[:300]
            print("  agg", d.get("aggregate_id"), "seq", d.get("seq"), "type", d.get("type"),
                  "at", d.get("appended_at_ms"), "data", dv if not isinstance(dv,(dict,list)) else json.dumps(dv,ensure_ascii=False)[:300])
c.close()
