# -*- coding: utf-8 -*-
import sqlite3, json, urllib.request
DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
sid = "ses_npe2hbz2c7fin45uyb4qnfwj"
c = sqlite3.connect(DB)
rows = list(c.execute(
    "select seq,type,data,appended_at_ms from event where aggregate_id=? and type like 'question.v2.%' order by seq",
    (sid,)))
print("SID", sid, "question_events:", len(rows))
for seq, typ, data, ts in rows:
    print(" seq=%s type=%s ts=%s data=%s" % (seq, typ, ts, data[:300]))
# kernel pool / shard process
with urllib.request.urlopen("http://127.0.0.1:23336/healthz", timeout=5) as r:
    h = json.loads(r.read().decode("utf-8", "replace"))
pool = h.get("pool", {})
print("KERNEL pid=%s role=%s" % (h.get("pid"), h.get("role")))
for s in pool.get("shards", []):
    print(" SHARD shard_id=%s pid=%s port=%s sessions_total=%s" % (
        s.get("shard_id"), s.get("pid"), s.get("port"), s.get("sessions_total")))
