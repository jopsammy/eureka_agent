import sqlite3, os, json, sys, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

home = os.path.expanduser("~")
cands = [
    os.path.join(home, ".local", "share", "opencode", "opencode-dev.db"),
    os.path.join(home, ".local", "share", "opencode", "opencode.db"),
]
l0 = "ses_eef3e23fbffeNSS8mAuuAr5VW7"
# chain1 ran ~18:27:36-18:30 local; ts window in ms epoch
ts_lo, ts_hi = 1791282100000, 1791282900000

for db in cands:
    print("=" * 70)
    print("DB:", os.path.basename(db))
    if not os.path.exists(db):
        print("MISSING")
        continue
    c = sqlite3.connect(db)
    scols = [r[1] for r in c.execute("PRAGMA table_info(session)")]
    if not scols:
        print("no session table")
        continue
    # 1) exact L0
    row = c.execute(
        "SELECT id, parent_id, agent, substr(title,1,70), time_created FROM session WHERE id=?", (l0,)
    ).fetchone()
    print("L0 exact:", row)
    # 2) time window sessions
    rows = c.execute(
        f"SELECT id, parent_id, agent, substr(title,1,70), time_created FROM session WHERE time_created BETWEEN {ts_lo} AND {ts_hi} ORDER BY time_created ASC"
    ).fetchall()
    print(f"sessions in window ({len(rows)}):")
    for r in rows:
        print("  ", r)
    c.close()
print("DONE")
