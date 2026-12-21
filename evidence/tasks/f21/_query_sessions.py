import sqlite3, os, datetime
db = os.path.expanduser('~/.local/share/opencode/opencode.db')
c = sqlite3.connect(db)
cutoff = 1759664800000  # 2026-10-05 18:00 CST
rows = list(c.execute(
    "SELECT id, title, time_created, parent_id FROM session WHERE time_created > ? ORDER BY time_created ASC",
    (cutoff,)))
for r in rows:
    ts = datetime.datetime.fromtimestamp(r[2] / 1000).strftime('%H:%M:%S')
    kind = 'child' if r[3] else 'root '
    print(ts, kind, r[0], (r[1] or '')[:70])
