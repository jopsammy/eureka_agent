# Dump GN-004 parts fully (report + config diff evidence) and tiny-window activity snapshot.
import io
import json
import os
import sqlite3
import sys
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

MAIN = os.path.expanduser(r"~\.local\share\opencode\opencode.db")
DEV = os.path.expanduser(r"~\.local\share\opencode\opencode-dev.db")


def hm(tc):
    return time.strftime("%H:%M:%S", time.localtime(tc / 1000))


# GN-004 parts of interest (by prefix)
GN004 = "ses_eee04ae5effe83baQBmaodBPYd"
WANT = [
    "prt_112061db9",   # final report text
    "prt_111fd381d",   # git diff bak-r3b vs current
    "prt_111fcefab",   # current state hash+mtime
    "prt_112010183",   # 4x stability loop
    "prt_112004909",   # write hashvar.py
]
conn = sqlite3.connect("file:%s?mode=ro" % MAIN.replace("\\", "/"), uri=True)
cur = conn.cursor()
for prefix in WANT:
    cur.execute("SELECT id, time_created, data FROM part WHERE session_id=? AND id LIKE ?", (GN004, prefix + "%"))
    for pid, tc, data in cur.fetchall():
        print("=" * 120)
        print("PART", pid, hm(tc))
        try:
            obj = json.loads(data)
            if obj.get("type") == "tool":
                st = obj.get("state") or {}
                print("TOOL", obj.get("tool"), st.get("status"))
                print("INPUT:", json.dumps(st.get("input"), ensure_ascii=False)[:1500])
                print("OUTPUT:")
                print((st.get("output") or "")[:4000])
            elif obj.get("type") == "reasoning":
                print("REASONING:", (obj.get("text") or "")[:4000])
            elif obj.get("type") == "text":
                print("TEXT:")
                print((obj.get("text") or "")[:8000])
        except Exception as exc:
            print("raw:", str(data)[:2000])
conn.close()

# tiny-window snapshots
windows = [
    ("W1 00:11:43~00:12:13", "2026-10-07 00:11:43", "2026-10-07 00:12:13"),
    ("W2 00:15:58~00:16:28", "2026-10-07 00:15:58", "2026-10-07 00:16:28"),
    ("W3 00:24:45~00:25:25", "2026-10-07 00:24:45", "2026-10-07 00:25:25"),
]
for label, a, b in windows:
    t0 = int(time.mktime(time.strptime(a, "%Y-%m-%d %H:%M:%S")) * 1000)
    t1 = int(time.mktime(time.strptime(b, "%Y-%m-%d %H:%M:%S")) * 1000)
    print()
    print("#" * 120)
    print(label)
    for dbname, dbpath in (("main", MAIN), ("dev", DEV)):
        conn = sqlite3.connect("file:%s?mode=ro" % dbpath.replace("\\", "/"), uri=True)
        cur = conn.cursor()
        cur.execute(
            "SELECT session_id, id, time_created, data FROM part WHERE time_created >= ? AND time_created <= ? AND data LIKE '%\"tool\"%' ORDER BY time_created",
            (t0, t1),
        )
        rows = cur.fetchall()
        print("--", dbname, "tool parts:", len(rows))
        for sid, pid, tc, data in rows:
            try:
                obj = json.loads(data)
                tool = obj.get("tool")
                st = obj.get("state") or {}
                inp = st.get("input") or {}
                desc = json.dumps(inp, ensure_ascii=False)[:160]
            except Exception:
                tool, desc = "?", str(data)[:160]
            print("   ", hm(tc), sid, tool, "|", desc)
        conn.close()
