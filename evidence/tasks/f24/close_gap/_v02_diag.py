import json, os, sqlite3, io
sub = "f13b4-c18-ask-8556763"
p = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")
c = sqlite3.connect("file:" + p + "?mode=ro", uri=True)
rows = c.execute("select data from part where data like ? order by id desc limit 10", ("%"+sub+"%",)).fetchall()
print("db parts:", len(rows))
for r in rows:
    d = json.loads(r[0])
    if d.get("type") == "tool":
        st = d.get("state") or {}
        print("TOOL", d.get("tool"), st.get("status"), str(st.get("input"))[:160], "| OUT:", str(st.get("output"))[:220], "| ERR:", str(st.get("error"))[:220])
    elif d.get("type") == "text":
        print("TEXT", str(d.get("text"))[:260])
# search event files
for base in [r"D:\eureka_agent\test_reports", r"D:\eureka_agent\modules"]:
    for dp, dn, fn in os.walk(base):
        for f in fn:
            if f.endswith((".jsonl",".log")):
                fp = os.path.join(dp,f)
                try: t=io.open(fp,encoding="utf-8",errors="replace").read()
                except Exception: continue
                if sub in t: print("FILE", fp)
