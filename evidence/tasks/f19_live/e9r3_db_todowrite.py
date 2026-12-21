import sqlite3, os, json, sys, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

db = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "opencode-dev.db")
c = sqlite3.connect(db)

print("=== todo table schema ===")
for r in c.execute("PRAGMA table_info(todo)"):
    print(" ", r[1], r[2])

print()
print("=== todo rows with e9r3 probe content ===")
rows = c.execute(
    "SELECT session_id, content, status, priority, position FROM todo WHERE content LIKE '%e9r3-todowrite-probe%'"
).fetchall()
print("count:", len(rows))
for r in rows:
    print(" ", r)

print()
print("=== part rows containing todowrite tool calls (recent) ===")
rows = c.execute(
    "SELECT session_id, time_created, substr(data,1,400) FROM part WHERE data LIKE '%\"todowrite\"%' ORDER BY time_created DESC LIMIT 12"
).fetchall()
print("count:", len(rows))
for sid, ts, d in rows:
    print("SESSION:", sid, "TS:", ts)
    print("   ", d.replace("\n", " ")[:380])
    print()

c.close()
print("DONE")
