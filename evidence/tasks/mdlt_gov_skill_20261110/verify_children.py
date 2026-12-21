# -*- coding: utf-8 -*-
import json, os, sqlite3, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DB = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
parent = "ses_e3c1c5537ffeoatw81HnazA1EW"
c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=5)

print("parent row:", list(c.execute("select id,agent,parent_id,time_created from session where id=?", (parent,))))
print("children:")
for r in c.execute("select id,agent,parent_id,time_created from session where parent_id=? order by time_created", (parent,)):
    print("  ", r)

print("\nskill parts per child:")
for (sid,) in c.execute("select id from session where parent_id=?", (parent,)):
    for (data,) in c.execute("select data from part where session_id=? and data like '%skill%'", (sid,)):
        p = json.loads(data)
        if p.get("type") == "tool" and p.get("tool") == "skill":
            st = p.get("state") or {}
            out = str(st.get("output") or "")
            print("  ", sid, "name=", (st.get("input") or {}).get("name"), "status=", st.get("status"),
                  "base=", [l for l in out.splitlines() if "Base directory" in l][:1])

print("\nparent user needle parts:", list(c.execute(
    "select count(*) from part where session_id=? and data like ?", (parent, "%MDLT-GOV-SKILL-%"))))
