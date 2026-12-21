import sqlite3, os, json, datetime
p = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
c = sqlite3.connect("file:" + p + "?mode=ro", uri=True)
sid = "ses_eb564517bffec2v01jFfXtA1Ev"
rows = c.execute("select id, data from part where session_id=? order by id desc limit 80", (sid,)).fetchall()
print("parts", len(rows))
for pid, data in rows[:40]:
    try: d = json.loads(data)
    except Exception: continue
    t = d.get("type")
    if t in ("tool",):
        print("TOOL", d.get("tool"), (d.get("state") or {}).get("status"), str((d.get("state") or {}).get("output"))[:120])
    elif t in ("text",):
        print("TEXT", str(d.get("text"))[:140].replace("\n"," "))
    else:
        print(t, str(d)[:160])
