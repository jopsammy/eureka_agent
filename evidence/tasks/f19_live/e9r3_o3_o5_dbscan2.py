# O5 DB scan v2: UTF-8 stdout, targeted queries.
import io
import os
import sqlite3
import sys
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

DBS = [
    ("main", os.path.expanduser(r"~\.local\share\opencode\opencode.db")),
    ("dev", os.path.expanduser(r"~\.local\share\opencode\opencode-dev.db")),
]

t0 = int(time.mktime(time.strptime("2026-10-07 00:00:00", "%Y-%m-%d %H:%M:%S")) * 1000)
t1 = int(time.mktime(time.strptime("2026-10-07 00:30:00", "%Y-%m-%d %H:%M:%S")) * 1000)


def hm(tc):
    return time.strftime("%H:%M:%S", time.localtime(tc / 1000))


for label, dbpath in DBS:
    print("=" * 100)
    print("DB", label)
    if not os.path.exists(dbpath):
        print("missing")
        continue
    conn = sqlite3.connect("file:%s?mode=ro" % dbpath.replace("\\", "/"), uri=True)
    cur = conn.cursor()

    print("-- [A] parts in window referencing global config path (write/edit/apply_patch/bash/read) --")
    cur.execute(
        "SELECT session_id, id, time_created, data FROM part WHERE time_created >= ? AND time_created <= ? "
        "AND (data LIKE '%config\\\\\\\\opencode\\\\\\\\opencode.json%' OR data LIKE '%config/opencode/opencode.json%') ORDER BY time_created",
        (t0, t1),
    )
    for sid, pid, tc, data in cur.fetchall():
        s = data if isinstance(data, str) else str(data)
        tool = None
        try:
            import json as _j
            obj = _j.loads(s)
            tool = obj.get("tool") or obj.get("type")
        except Exception:
            pass
        print("  ", hm(tc), sid, pid, "| tool:", tool)
        print("     ", s[:400].replace("\\n", " "))

    print()
    print("-- [B] parts in window containing 'deepseek-flash' --")
    cur.execute("SELECT session_id, id, time_created, data FROM part WHERE time_created >= ? AND time_created <= ? AND data LIKE '%deepseek-flash%' ORDER BY time_created", (t0, t1))
    cnt = 0
    for sid, pid, tc, data in cur.fetchall():
        cnt += 1
        s = data if isinstance(data, str) else str(data)
        print("  ", hm(tc), sid, pid, s[:300].replace("\\n", " "))
    print("  total:", cnt)

    print()
    print("-- [C] bash tool calls in window with 'opencode.json' in command --")
    cur.execute(
        "SELECT session_id, id, time_created, data FROM part WHERE time_created >= ? AND time_created <= ? "
        "AND data LIKE '%\"tool\":\"bash\"%' AND data LIKE '%opencode.json%' ORDER BY time_created",
        (t0, t1),
    )
    for sid, pid, tc, data in cur.fetchall():
        s = data if isinstance(data, str) else str(data)
        print("  ", hm(tc), sid, pid, s[:500].replace("\\n", " "))

    conn.close()
    print()
