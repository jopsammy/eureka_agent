# -*- coding: utf-8 -*-
"""案26 勘察：UI topic ↔ 核会话映射 + message_blocks 委派块有无。"""
import json
import sqlite3

DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
con = sqlite3.connect(DB)
cur = con.cursor()

rows = cur.execute(
    "select id, name, agent_session_id, parent_session_id, updated_at from sessions "
    "where id like '%768_4d2dad0c%' or agent_session_id like '%f3347e160ffe%' "
    "order by updated_at desc").fetchall()
print("== sessions 映射 ==")
for r in rows:
    print("SESSION:", {"id": r[0], "name": (r[1] or "")[:24],
                       "agent_session_id": (r[2] or "")[-20:],
                       "parent": (r[3] or "")[-12:], "updated": str(r[4])[:19]})

tabs = [r[0] for r in cur.execute(
    "select name from sqlite_master where type='table'").fetchall()]
print("== tables ==", tabs)
for t in ("message_blocks", "blocks"):
    if t in tabs:
        cols = [r[1] for r in con.execute(f"PRAGMA table_info({t})").fetchall()]
        print(f"== {t} cols ==", cols)
        rr = con.execute(f"select * from {t} order by rowid desc limit 6").fetchall()
        for x in rr:
            print(t.upper() + ":", str(x)[:260])
con.close()
