# -*- coding: utf-8 -*-
"""Read-only: inspect full assistant message JSON + text parts shape."""
import json
import os
import sqlite3

DB = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=5)
sid = "ses_e1ca691dbffeOmm1pGWVIG2eof"
print("=== messages in", sid, "===")
for mid, tc, data in c.execute("select id, time_created, data from message where session_id=? order by time_created", (sid,)):
    d = json.loads(data)
    print(mid, d.get("role"), "model=", d.get("model"), "modelID=", d.get("modelID"), "providerID=", d.get("providerID"),
          "agent=", d.get("agent"), "keys=", sorted(d.keys()))
print("=== part types in session ===")
from collections import Counter
cnt = Counter()
for (data,) in c.execute("select data from part where session_id=?", (sid,)):
    cnt[json.loads(data).get("type")] += 1
print(cnt)
print("=== last assistant text parts ===")
q = """select p.id, p.time_created, p.data, m.data from part p join message m on p.message_id=m.id
       where p.session_id=? and json_extract(m.data,'$.role')='assistant'
       order by p.time_created desc limit 12"""
for pid, tc, pdata, mdata in c.execute(q, (sid,)):
    pd = json.loads(pdata)
    md = json.loads(mdata)
    print(pid, tc, pd.get("type"), "| msg.model=", md.get("model"), "| text=", str(pd.get("text"))[:80])
