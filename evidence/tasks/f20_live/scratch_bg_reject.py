# -*- coding: utf-8 -*-
import json, os, sqlite3, sys, time
sys.stdout.reconfigure(encoding="utf-8")
KERNEL_DB = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "opencode-dev.db")
SID = "ses_ef4a0130affeuqrG2Xl5Yh6SvE"
NEEDLE = "F20R1-1791192145"

con = sqlite3.connect(KERNEL_DB)
print("== task tool parts in main session ==")
rows = con.execute("SELECT data FROM part WHERE session_id=? ORDER BY time_created", (SID,)).fetchall()
for (raw,) in rows:
    try:
        p = json.loads(raw)
    except Exception:
        continue
    if p.get("type") == "tool" and p.get("tool") == "task":
        st = p.get("state") or {}
        inp = st.get("input")
        if isinstance(inp, str):
            try: inp = json.loads(inp)
            except Exception: inp = {}
        out = st.get("output")
        outs = json.dumps(out, ensure_ascii=False)[:400] if out else ""
        print(f"- desc={inp.get('description') if isinstance(inp,dict) else None} bg={inp.get('background') if isinstance(inp,dict) else None} status={st.get('status')}")
        print(f"  output: {outs}")
    elif p.get("type") == "text":
        pass
print("== assistant text tail ==")
for (raw,) in rows:
    try:
        p = json.loads(raw)
    except Exception:
        continue
    if p.get("type") == "text" and p.get("text") and "OPENCO" in (p.get("text") or ""):
        print(p["text"][:1200])
con.close()

print("== agents.db mapping write timing probe ==")
# updated_at vs created_at for wpueu2fxe
cdb = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
c2 = sqlite3.connect(cdb)
r = c2.execute("SELECT id, agent_session_id, created_at, updated_at FROM sessions WHERE id IN ('session_1791192191229_wpueu2fxe','session_1791192227558_4xmlpjg93')").fetchall()
for x in r:
    print(x)
c2.close()
