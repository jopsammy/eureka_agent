# -*- coding: utf-8 -*-
import hashlib
import json
import os
import sqlite3
import sys

RD = sys.argv[1]
F = r"D:\eureka_agent\modules\模块14_崔判官系统\cui\producer.py"


def sha2(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return "sha256:" + h.hexdigest()


print("producer_sha", sha2(F))
r = json.load(open(os.path.join(RD, "redgreen_report.json"), encoding="utf-8"))
print("new_s0_bytes", r["new_s0"]["bytes_after_len_sum_per_pub"])
print("old_s0_trigs", r["old_s0"]["turn_triggers"])
print("new_s0_trigs", r["new_s0"]["turn_triggers"])
print("old_s2_wi", r["old_s2"]["step_wi_set"], "new_s2_wi", r["new_s2"]["step_wi_set"])
db = os.path.join(RD, "kernel", "truth_eureka.db")
rows = {}
if os.path.isfile(db):
    c = sqlite3.connect(db)
    tabs = [x[0] for x in c.execute("select name from sqlite_master where type='table'")]
    for t in tabs:
        try:
            rows[t] = c.execute('select count(*) from "%s"' % t).fetchone()[0]
        except Exception:
            pass
    c.close()
print("db_rows", rows)
