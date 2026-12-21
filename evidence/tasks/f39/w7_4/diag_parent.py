# -*- coding: utf-8 -*-
import sqlite3, os, sys, json, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
db = r"D:\eureka_agent\test_reports\instances\dev-47\userData\Data\agents.db"
cherries = ["session_1794095262542_b268i1w2b", "session_1794095264936_o8ge0q1rt",
            "session_1794095269493_p4yymowmo", "session_1794095271612_s3mrtuk18"]
con = sqlite3.connect("file:%s?mode=ro" % db.replace("\\", "/"), uri=True)
con.execute("PRAGMA query_only=ON")
for c in cherries:
    rows = con.execute("SELECT id, name, agent_session_id, parent_session_id FROM sessions WHERE id=?", (c,)).fetchall()
    print(c, "->", rows)
con.close()

ROOT = r"D:\eureka_agent"
K = "http://127.0.0.1:4096"
Q = "?directory=" + urllib.parse.quote(ROOT)
op = urllib.request.build_opener(urllib.request.ProxyHandler({}))

def get(p):
    with op.open(K + p + Q, timeout=10) as r:
        return json.loads(r.read().decode("utf-8", "replace"))

for kid in ["ses_e4796cb8bffeR5wqc3sZNZAP3a", "ses_e4796b9adffeIVlxtXXKMO0gB1"]:
    print("=== messages", kid)
    try:
        msgs = get("/session/%s/message" % kid)
    except Exception as e:
        print("err", e); continue
    for m in (msgs or []):
        info = m.get("info") if isinstance(m, dict) else {}
        role = (info or {}).get("role")
        for p in (m.get("parts") or []):
            if not isinstance(p, dict):
                continue
            t = p.get("type")
            if t == "text" and p.get("text"):
                print("  ", role, "TEXT", repr(str(p.get("text"))[:120]))
            elif t == "tool":
                st = p.get("state") or {}
                print("  ", role, "TOOL", p.get("tool"), st.get("status"),
                      "in=", json.dumps(st.get("input") or {}, ensure_ascii=False)[:160],
                      "out=", json.dumps(st.get("output") or "", ensure_ascii=False)[:120])
