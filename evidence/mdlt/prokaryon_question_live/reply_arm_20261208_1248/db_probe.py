# -*- coding: utf-8 -*-
import sqlite3, json, sys, os
db = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
c = sqlite3.connect(db)
tables = [r[0] for r in c.execute("select name from sqlite_master where type='table'")]
print("TABLES:", tables)
for t in tables:
    if t in ("event", "event_log", "events"):
        cols = [x[1] for x in c.execute("pragma table_info(%s)" % t)]
        print("COLS", t, ":", cols)
        n = list(c.execute("select count(*) from %s" % t))[0][0]
        print("COUNT", t, "=", n)
        try:
            rows = list(c.execute("select * from %s where type like '%%question%%' order by rowid desc limit 5" % t))
            print("Q_ROWS", len(rows))
            desc = [d[0] for d in c.execute("select * from %s limit 0" % t).description]
            for r in rows:
                d = dict(zip(desc, r))
                print(json.dumps(d, ensure_ascii=False, default=str)[:800])
        except Exception as e:
            print("Q_QUERY_ERR", e)
