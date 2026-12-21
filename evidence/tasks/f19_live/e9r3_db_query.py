import sqlite3, os, json, sys, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

home = os.path.expanduser("~")
cands = [
    os.path.join(home, ".local", "share", "opencode", "opencode.db"),
    os.path.join(home, ".local", "share", "opencode", "opencode-dev.db"),
]
for db in cands:
    print("=" * 70)
    print("DB:", db, "exists:", os.path.exists(db), "size:", os.path.getsize(db) if os.path.exists(db) else 0)
    if not os.path.exists(db):
        continue
    c = sqlite3.connect(db)
    tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    print("tables:", tables)
    scols = [r[1] for r in c.execute("PRAGMA table_info(session)")]
    print("session cols:", scols)
    pcols = None
    if "part" in tables:
        pcols = [r[1] for r in c.execute("PRAGMA table_info(part)")]
        print("part cols:", pcols)
    if "message" in tables:
        print("message cols:", [r[1] for r in c.execute("PRAGMA table_info(message)")])
    print()
    # find L0 session from chain1
    l0 = "ses_eef3e23fbffeNSS8mAuuAr5VW7"
    if scols:
        idcol = "id"
        pcol = "parent_id" if "parent_id" in scols else ("parentID" if "parentID" in scols else None)
        acol = "agent" if "agent" in scols else None
        tcol = "title" if "title" in scols else None
        if pcol and acol:
            print("--- session chain around L0 ---")
            row = c.execute(f"SELECT id, {pcol}, {acol}, {tcol}, time_created FROM session WHERE id=?", (l0,)).fetchone()
            print("L0:", row)
            if row:
                kids = c.execute(f"SELECT id, {pcol}, {acol}, {tcol}, time_created FROM session WHERE {pcol}=?", (l0,)).fetchall()
                for k in kids:
                    print("  L1:", k)
                    grand = c.execute(f"SELECT id, {pcol}, {acol}, {tcol}, time_created FROM session WHERE {pcol}=?", (k[0],)).fetchall()
                    for g in grand:
                        print("    L2:", g)
            print()
            print("--- recent sessions (last 8 by time_created) ---")
            for r in c.execute(f"SELECT id, {pcol}, {acol}, {tcol}, time_created FROM session ORDER BY time_created DESC LIMIT 8"):
                print(r)
    break
