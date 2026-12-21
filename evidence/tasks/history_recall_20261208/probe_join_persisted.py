# -*- coding: utf-8 -*-
import sqlite3

AGENTS = r"C:\Users\jopsa\AppData\Roaming\EurekaAgentDev\Data\agents.db"
TRUTH = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"

a = sqlite3.connect(f"file:{AGENTS}?mode=ro", uri=True)
a.row_factory = sqlite3.Row
t = sqlite3.connect(f"file:{TRUTH}?mode=ro", uri=True)
t.row_factory = sqlite3.Row

cols = [r["name"] for r in a.execute("PRAGMA table_info(sessions)")]
print("sessions cols:", cols)

# observed GetHistory (cherry id -> persistedCount) from app.2026-12-08.log
observed = {
    "session_1796712657020_fg34uhsuy": 2,
    "session_1796712656989_gcc1qmoxo": 4,
    "session_1796712656959_4m8wmm7nf": 2,
    "session_1796712656927_wsel1phdl": 2,
}

print("\n=== cherry -> kernel -> rm_message counts (2026-12-08 observed) ===")
for cherry, persisted in observed.items():
    row = a.execute("SELECT * FROM sessions WHERE id=?", (cherry,)).fetchone()
    if row is None:
        print(f"  {cherry}: NOT IN agents.db")
        continue
    kern = row["agent_session_id"] if "agent_session_id" in cols else None
    n = None
    users = None
    if kern:
        n = t.execute("SELECT COUNT(*) FROM rm_message WHERE session_id=?", (kern,)).fetchone()[0]
        users = t.execute("SELECT COUNT(*) FROM rm_message WHERE session_id=? AND role='user'", (kern,)).fetchone()[0]
    print(f"  {cherry} persistedCount={persisted} -> kernel={kern} rm_message={n} user={users}")

print("\n=== distribution: sessions by rm_message count bucket ===")
for lo, hi in [(0, 2), (3, 5), (6, 10), (11, 20), (21, 50), (51, 200)]:
    n = t.execute(
        "SELECT COUNT(*) FROM (SELECT session_id, COUNT(*) c FROM rm_message GROUP BY session_id HAVING c>=? AND c<=?)",
        (lo, hi),
    ).fetchone()[0]
    print(f"  {lo}-{hi}: {n}")
print("sessions with exactly 2 rm_message:", t.execute(
    "SELECT COUNT(*) FROM (SELECT session_id, COUNT(*) c FROM rm_message GROUP BY session_id HAVING c=2)").fetchone()[0])
print("sessions with exactly 2 rm_message AND 1 user:", t.execute(
    "SELECT COUNT(*) FROM (SELECT session_id, COUNT(*) c, SUM(role='user') u FROM rm_message GROUP BY session_id HAVING c=2 AND u=1)").fetchone()[0])

a.close(); t.close()
