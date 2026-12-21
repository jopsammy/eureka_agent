import json
import os
import sqlite3

DB = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=5)
sid = "ses_e1c4ee528ffeRi1hvcSl3MTzyS"
print("session:", c.execute("select id,agent,model,time_created,time_updated from session where id=?", (sid,)).fetchone())
print("--- messages ---")
for mid, tc, data in c.execute("select id,time_created,data from message where session_id=? order by time_created", (sid,)):
    d = json.loads(data)
    print("MSG", mid, d.get("role"), "modelID=", d.get("modelID"), "provider=", d.get("providerID"),
          "finish=", d.get("finish"), "err=", str(d.get("error"))[:100])
print("--- parts (role, type, text tail) ---")
q = """select p.message_id, json_extract(m.data,'$.role'), json_extract(p.data,'$.type'),
              json_extract(p.data,'$.text'), p.time_created
       from part p join message m on p.message_id=m.id
       where p.session_id=? order by p.time_created"""
for r in c.execute(q, (sid,)):
    print(r[0], r[1], r[2], r[4], repr(str(r[3]))[:140])
print("--- sessions created after 17:28 (epoch ms>1794821280000) ---")
for r in c.execute("select id,parent_id,agent,model,time_created from session where time_created>? order by time_created", (1794821280000,)):
    print(r)
