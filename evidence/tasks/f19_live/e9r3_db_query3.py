import sqlite3, os, sys, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

db = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "opencode-dev.db")
c = sqlite3.connect(db)

ts_lo, ts_hi = 1791282650000, 1791282880000  # 18:30:50 - 18:34:40 local
rows = c.execute(
    f"SELECT id, parent_id, agent, substr(title,1,72), time_created FROM session WHERE time_created BETWEEN {ts_lo} AND {ts_hi} ORDER BY time_created ASC"
).fetchall()
print(f"sessions in window ({len(rows)}):")
by_id = {}
for r in rows:
    by_id[r[0]] = r
    print(" ", r)

print()
print("--- chain roots ---")
for r in rows:
    if r[1] is None:
        print("ROOT:", r[0], r[2], r[3])
print()
print("--- full chains (walk parents) ---")
for r in rows:
    sid, parent = r[0], r[1]
    # walk up
    line = [sid]
    cur = parent
    guard = 0
    while cur and guard < 10:
        line.append("<-" + cur)
        pr = by_id.get(cur)
        if pr is None:
            extra = c.execute("SELECT id, parent_id, agent FROM session WHERE id=?", (cur,)).fetchone()
            line.append("(" + str(extra) + ")")
            break
        cur = pr[1]
        guard += 1
    print(" ".join(line), "| agent:", r[2])

print()
print("--- permissions of chain sessions ---")
for r in rows:
    perm = c.execute("SELECT permission FROM session WHERE id=?", (r[0],)).fetchone()
    print(r[0], r[2], "|", perm[0])

c.close()
