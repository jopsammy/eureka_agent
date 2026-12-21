# -*- coding: utf-8 -*-
import sqlite3, json
from collections import Counter

DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
c.row_factory = sqlite3.Row

print("=== session size distribution (rm_message) ===")
print("sessions total:", c.execute("select count(distinct session_id) from rm_message").fetchone()[0])
print("sessions >50 msgs:", c.execute("select count(*) from (select session_id,count(*) n from rm_message group by session_id having n>50)").fetchone()[0])
print("sessions >200 msgs:", c.execute("select count(*) from (select session_id,count(*) n from rm_message group by session_id having n>200)").fetchone()[0])
print("max msgs:", c.execute("select max(n) from (select count(*) n from rm_message group by session_id)").fetchone()[0])

print("=== createdAt ties across all rm_message ===")
tie = c.execute("select count(*) from (select session_id,created_at_ms,count(*) n from rm_message group by session_id,created_at_ms having n>1)").fetchone()[0]
print("tie groups:", tie)
for r in c.execute("select session_id,created_at_ms,count(*) n,group_concat(role) roles from rm_message group by session_id,created_at_ms having n>1 order by n desc limit 6"):
    print("  TIE", r["session_id"], r["created_at_ms"], "n=", r["n"], "roles=", r["roles"])

print("=== polled sessions parent (child?) ===")
polled = ["ses_4vqws52bmd7ukgpynv3xbjlh", "ses_npe2hbz2c7fin45uyb4qnfwj",
          "ses_rvncbrl7n7rjnbbyys22ruc2", "ses_6y5rwvay22yskfpysfpwldl4",
          "ses_uhdbynuyxa3srbu2btxkutyg", "ses_k5vb244ak6ipmdpngnffkhyy"]
for sid in polled:
    row = c.execute("select data from event where aggregate_id=? and type='session.created' limit 1", (sid,)).fetchone()
    n = c.execute("select count(*) from rm_message where session_id=?", (sid,)).fetchone()[0]
    if row:
        d = json.loads(row["data"]) if isinstance(row["data"], str) else (row["data"] or {})
        parent = d.get("parentID") or d.get("parent_id")
        print(f"  {sid} parent={parent!r} title={str(d.get('title'))[:30]!r} msgs={n}")
    else:
        print(f"  {sid} no session.created msgs={n}")
c.close()
