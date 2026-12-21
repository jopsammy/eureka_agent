# -*- coding: utf-8 -*-
"""Debug: inspect event type/data shapes for a tree_short root session."""
import json, sqlite3

DB = r"D:\eureka_agent\test_reports\r17\arms\clean\kernel-data-70\truth_eureka.db"
SID = "ses_lodz2wjr4jk7bya3sdlona3e"  # S1-05 root

con = sqlite3.connect("file:" + DB + "?immutable=1", uri=True)
rows = list(con.execute(
    "select seq,type,data from event where aggregate_id=? order by seq", (SID,)))
print("n events for root:", len(rows))
from collections import Counter
print("types:", Counter(t for _, t, _ in rows))
shown = 0
for seq, typ, data in rows:
    if shown >= 8:
        break
    try:
        d = json.loads(data)
    except Exception:
        d = data
    s = json.dumps(d, ensure_ascii=False)
    print("--- seq", seq, "type", typ, "len", len(s))
    print(s[:900])
    shown += 1
