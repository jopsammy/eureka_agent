import sqlite3, os, sys, io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

db = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "opencode-dev.db")
c = sqlite3.connect(db)
l1 = "ses_eef391428ffepjAbo5nKpGJgn1"
row = c.execute("SELECT id, parent_id, agent, title, time_created, permission FROM session WHERE id=?", (l1,)).fetchone()
print("L1(chain3):", row)
if row and row[1]:
    l0 = c.execute("SELECT id, parent_id, agent, title, time_created, permission FROM session WHERE id=?", (row[1],)).fetchone()
    print("L0(chain3):", l0)
c.close()
