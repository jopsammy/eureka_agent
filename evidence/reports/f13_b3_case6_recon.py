# -*- coding: utf-8 -*-
"""案6 前置侦察：agents.db 表清单 + messages 表结构样例。零写入。"""
import sqlite3

DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
con = sqlite3.connect(DB)
cur = con.cursor()
tables = [r[0] for r in cur.execute("select name from sqlite_master where type='table'").fetchall()]
print("tables:", tables)
for t in tables:
    n = cur.execute(f"select count(*) from {t}").fetchone()[0]
    print(f"  {t}: {n} rows")
    if n and t != "sessions":
        cols = [d[0] for d in cur.execute(f"select * from {t} limit 1").description]
        print("    cols:", cols)
        row = cur.execute(f"select * from {t} order by rowid desc limit 1").fetchone()
        print("    last:", str(row)[:200])
con.close()
