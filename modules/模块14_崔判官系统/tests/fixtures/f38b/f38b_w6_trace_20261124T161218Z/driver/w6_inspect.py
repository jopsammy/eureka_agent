# -*- coding: utf-8 -*-
import json
import os
import sqlite3
import sys

RD = sys.argv[1]
sub = sys.argv[2] if len(sys.argv) > 2 else "smoke2"
rd = os.path.join(RD, sub)
cr = json.load(open(os.path.join(rd, "collector_report.json"), encoding="utf-8-sig"))
print("collector", cr.get("status"), cr.get("reason"))
print("srep", json.dumps(cr.get("session_reports"), ensure_ascii=False))
sids = [s["session_id"] for s in json.load(open(os.path.join(rd, "sessions.json"), encoding="utf-8-sig"))["sessions"]]
print("sids", sids)
db = os.path.join(RD, "kernel", "truth_eureka.db")
c = sqlite3.connect(db)
cols = [r[1] for r in c.execute("PRAGMA table_info(event)")]
print("event cols", cols)
agg_col = "aggregate_id" if "aggregate_id" in cols else ("session_id" if "session_id" in cols else cols[0])
for sid in sids:
    print("== session", sid)
    q = 'select type, count(*) from event where %s = ? group by type' % agg_col
    for r in c.execute(q, (sid,)):
        print("  ", r)
try:
    print("sample tool.called rows:")
    q2 = "select type, data from event where type like '%tool%' order by rowid desc limit 8"
    for t, d in c.execute(q2):
        print("  ", t, (d or "")[:200])
except Exception as e:
    print("q2 err", e)
