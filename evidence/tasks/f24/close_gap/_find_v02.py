import os, glob, sqlite3, io, json
needle = "f13b4-c18-ask-5213128"
root = r"D:\eureka_agent"
hits = []
for base in [os.path.join(root,"test_reports"), os.path.join(root,"modules")]:
    for dirpath, dirs, files in os.walk(base):
        for fn in files:
            if fn.endswith((".jsonl", ".log", ".json")):
                p = os.path.join(dirpath, fn)
                try:
                    t = io.open(p, encoding="utf-8", errors="replace").read()
                except Exception:
                    continue
                if needle in t:
                    hits.append(p)
print("file hits:", len(hits))
for h in hits[:20]: print(" ", h)
p = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
c = sqlite3.connect("file:" + p + "?mode=ro", uri=True)
rows = c.execute("select id, session_id, substr(data,1,300) from part where data like ? limit 10", ("%"+needle+"%",)).fetchall()
print("db part hits:", len(rows))
for r in rows: print(" ", r[0][:36], r[1], r[2][:200])
