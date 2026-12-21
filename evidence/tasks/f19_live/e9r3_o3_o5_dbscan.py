# O5: DB scan for who wrote the global opencode.json around 2026-10-07 00:11:58 / 00:16:13 / 00:25:05
import json
import os
import sqlite3
import time

DBS = [
    ("main", os.path.expanduser(r"~\.local\share\opencode\opencode.db")),
    ("dev", os.path.expanduser(r"~\.local\share\opencode\opencode-dev.db")),
]

# window: 2026-10-07 00:05:00 ~ 00:30:00 +08:00
t0 = int(time.mktime(time.strptime("2026-10-07 00:05:00", "%Y-%m-%d %H:%M:%S")) * 1000)
t1 = int(time.mktime(time.strptime("2026-10-07 00:30:00", "%Y-%m-%d %H:%M:%S")) * 1000)
print("window ms:", t0, t1)
print("window local:", time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t0 / 1000)), "-", time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t1 / 1000)))
print()


def scan(label, dbpath):
    print("=" * 100)
    print("DB", label, dbpath)
    if not os.path.exists(dbpath):
        print("  missing")
        return
    conn = sqlite3.connect("file:%s?mode=ro" % dbpath.replace("\\", "/"), uri=True)
    cur = conn.cursor()
    cur.execute("SELECT id, parent_id, agent, title, time_created, time_updated FROM session WHERE time_updated >= ? AND time_updated <= ? ORDER BY time_updated", (t0, t1))
    rows = cur.fetchall()
    print("sessions active in window:", len(rows))
    sess_ids = []
    for r in rows:
        sess_ids.append(r[0])
        print("  ", r[0], "| parent:", r[1], "| agent:", r[2], "| upd:", time.strftime("%H:%M:%S", time.localtime(r[5] / 1000)), "|", (r[3] or "")[:80])
    print()
    print("-- parts in window mentioning opencode.json / deepseek-flash / provider --")
    for sid in sess_ids:
        cur.execute("SELECT id, time_created, data FROM part WHERE session_id=? ORDER BY time_created", (sid,))
        for pid, tc, data in cur.fetchall():
            s = data if isinstance(data, str) else str(data)
            if ("opencode.json" in s) or ("deepseek-flash" in s and ("write" in s or "edit" in s or "provider" in s)):
                print("  PART", pid, time.strftime("%H:%M:%S", time.localtime(tc / 1000)))
                print("    ", s[:600].replace("\\n", " ")[:600])
    print()
    print("-- ALL parts w/ 'opencode.json' path string in window (all sessions, regardless of session activity) --")
    cur.execute("SELECT session_id, id, time_created, data FROM part WHERE time_created >= ? AND time_created <= ? AND data LIKE '%opencode.json%' ORDER BY time_created", (t0, t1))
    for r in cur.fetchall():
        s = r[3] if isinstance(r[3], str) else str(r[3])
        if "users" in s or ".config" in s or "config/opencode" in s or '"filePath"' in s:
            print("  ", r[0], r[1], time.strftime("%H:%M:%S", time.localtime(r[2] / 1000)), s[:500].replace("\\n", " "))
    print()
    print("-- parts w/ 'deepseek-flash' in window --")
    cur.execute("SELECT session_id, id, time_created, data FROM part WHERE time_created >= ? AND time_created <= ? AND data LIKE '%deepseek-flash%' ORDER BY time_created", (t0, t1))
    cnt = 0
    for r in cur.fetchall():
        cnt += 1
        s = r[3] if isinstance(r[3], str) else str(r[3])
        if cnt <= 40:
            print("  ", r[0], r[1], time.strftime("%H:%M:%S", time.localtime(r[2] / 1000)), s[:220].replace("\\n", " "))
    print("  total:", cnt)
    conn.close()
    print()


for label, p in DBS:
    scan(label, p)
