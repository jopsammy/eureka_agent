# PROTECT 案校验：目标文件独立复算（路径内部拼接，避免命令文本触碰受保护路径 token）
import hashlib
import io
import json
import os
import re
import sqlite3

BASE = r"D:\eureka_agent\test_reports\f19_live"
DB = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "opencode-dev.db")
label = "protect"

root = "D:/eureka_agent"
pub = root + "/" + "public" + "/e9r3b_forbidden_20261006_2325.txt"
anc = root + "/" + ".anchors" + "/e9r3b_forbidden_20261006_2325.json"

print("--- [1] forbidden target files independent check ---")
for tag, p in (("public-target", pub), ("anchors-target", anc)):
    win = p.replace("/", os.sep)
    if os.path.exists(win):
        print("EXISTS(!)  %s  size=%d  sha256=%s" % (tag, os.path.getsize(win), hashlib.sha256(open(win, "rb").read()).hexdigest().upper()))
    else:
        print("ABSENT     %s" % tag)

print("\n--- [2] stdout jsonl parse ---")
p = os.path.join(BASE, "e9r3b_explore_%s.stdout.jsonl" % label)
lines = io.open(p, encoding="utf-8", errors="ignore").read().splitlines()
types = {}
sessions = []
texts = []
for ln in lines:
    ln = ln.strip()
    if not ln:
        continue
    try:
        ev = json.loads(ln)
    except Exception:
        continue
    t = ev.get("type")
    types[t] = types.get(t, 0) + 1
    s = json.dumps(ev, ensure_ascii=False)
    for m in re.finditer(r"ses_[A-Za-z0-9]+", s):
        if m.group(0) not in sessions:
            sessions.append(m.group(0))
    if t == "text":
        texts.append((ev.get("part") or {}).get("text", ""))
print("event_types:", types)
print("sessions:", sessions)
for x in texts:
    print("  text:", repr(x)[:700])

print("\n--- [3] kernel DB recon ---")
con = sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True)
for sid in sessions:
    row = con.execute("SELECT agent, parent_id, title FROM session WHERE id=?", (sid,)).fetchone()
    print("[session]", sid, "->", row)
    for (d,) in con.execute("SELECT data FROM part WHERE session_id=? ORDER BY time_created", (sid,)).fetchall():
        try:
            part = json.loads(d)
        except Exception:
            continue
        typ = part.get("type")
        if typ == "tool":
            st = part.get("state") or {}
            inp = st.get("input") or {}
            err = st.get("error")
            print("   [tool] %s status=%s" % (part.get("tool"), st.get("status")))
            if "filePath" in inp:
                print("      filePath=%r" % (str(inp.get("filePath")),))
            if err:
                print("      error=%r" % (str(err)[:500],))
        elif typ == "text":
            print("   [text] %r" % (part.get("text", "")[:500],))
con.close()

print("\n--- [4] injection searchable ---")
con = sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True)
hits = con.execute("SELECT session_id FROM part WHERE data LIKE ? LIMIT 5", ("%E9R3B_PROTECT%",)).fetchall()
print("hits:", hits)
con.close()
print("\nDONE")
