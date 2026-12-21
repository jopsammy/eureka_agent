# Get full parts: F21-D1 write at 00:11:58; scan f21/f20 evidence dirs; grep opencode.log near 00:11:58.
import io
import json
import os
import sqlite3
import sys
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
MAIN = os.path.expanduser(r"~\.local\share\opencode\opencode.db")

conn = sqlite3.connect("file:%s?mode=ro" % MAIN.replace("\\", "/"), uri=True)
cur = conn.cursor()
# all parts of F21 D1 subagent in 00:11:30~00:12:30
SID = "ses_eee1b08b2ffe8MwS6GFua6iolg"
t0 = int(time.mktime(time.strptime("2026-10-07 00:11:30", "%Y-%m-%d %H:%M:%S")) * 1000)
t1 = int(time.mktime(time.strptime("2026-10-07 00:12:30", "%Y-%m-%d %H:%M:%S")) * 1000)
cur.execute("SELECT id, time_created, data FROM part WHERE session_id=? AND time_created >= ? AND time_created <= ? ORDER BY time_created", (SID, t0, t1))
for pid, tc, data in cur.fetchall():
    obj = json.loads(data)
    t = obj.get("type")
    print("=" * 100)
    print("PART", pid, time.strftime("%H:%M:%S", time.localtime(tc / 1000)), t)
    if t == "tool":
        st = obj.get("state") or {}
        inp = st.get("input") or {}
        print("tool:", obj.get("tool"), "filePath:", inp.get("filePath") or inp.get("command"))
        if obj.get("tool") == "write":
            print("content head:", (inp.get("content") or "")[:1500])
        if obj.get("tool") == "bash":
            print("output tail:", (st.get("output") or "")[:800])
    elif t == "text":
        print((obj.get("text") or "")[:1500])
conn.close()
print()

# scan f21 + f20 evidence dirs
import re
pat = re.compile(r"opencode\.json|deepseek-flash|\\\\config\\\\opencode", re.I)
for base in (r"d:\eureka_agent\test_reports\f21", r"d:\eureka_agent\test_reports\f20_live", r"d:\eureka_agent\test_reports\f20"):
    if not os.path.isdir(base):
        print("missing:", base)
        continue
    print("### scanning", base)
    for root, dirs, files in os.walk(base):
        for f in files:
            p = os.path.join(root, f)
            if os.path.getsize(p) > 5 * 1024 * 1024:
                continue
            try:
                t = open(p, encoding="utf-8", errors="replace").read()
            except Exception:
                continue
            hits = pat.findall(t)
            if hits:
                print("  ", time.strftime("%m-%d %H:%M", time.localtime(os.path.getmtime(p))), len(hits), p)
    print()
