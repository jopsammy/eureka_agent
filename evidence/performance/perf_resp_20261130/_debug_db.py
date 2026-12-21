import sqlite3, json
db = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
c = sqlite3.connect("file:%s?mode=ro" % db.replace("\\", "/"), uri=True)
cur = c.cursor()
tables = [r[0] for r in cur.execute("select name from sqlite_master where type='table'")]
print("tables", tables)
sid = "ses_gokixvnami5kqmlxevxt2ri6"
for t in tables:
    cols = [r[1] for r in cur.execute("PRAGMA table_info(%s)" % t)]
    if any(k in cols for k in ("aggregate_id", "session_id", "seq")):
        print("TABLE", t, cols)
        try:
            rows = cur.execute("select * from %s where aggregate_id=? order by seq" % t, (sid,)).fetchall() if "aggregate_id" in cols else []
        except Exception as e:
            rows = []
            print("  err", e)
        for r in rows:
            d = dict(zip(cols, r))
            print("  seq", d.get("seq"), "type", d.get("type"), "data", json.dumps(d.get("data"), ensure_ascii=False)[:500] if isinstance(d.get("data"), (dict, list)) or d.get("data") else d.get("data"))
c.close()
