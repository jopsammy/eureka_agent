# -*- coding: utf-8 -*-
"""Map a cherry session id -> kernel session id via agents.db (read-only copy)."""
import sqlite3, json, shutil, os, sys

SRC = r"C:\Users\jopsa\AppData\Roaming\EurekaAgent\Data\agents.db"
TMP = r"D:\eureka_agent\test_reports\final_reply_drop_20261209\run_20261209_2002\agents_ro.db"
shutil.copy2(SRC, TMP)  # copy to avoid locking the live DB
con = sqlite3.connect(TMP); con.row_factory = sqlite3.Row
cur = con.cursor()
print("=== tables ===")
tabs=[r[0] for r in cur.execute("select name from sqlite_master where type='table'")]
print(tabs)
target = sys.argv[1] if len(sys.argv)>1 else "session_1796816281126_dvdykrh86"
for t in tabs:
    cols=[d[1] for d in cur.execute(f"PRAGMA table_info({t})")]
    if not any('session' in c.lower() for c in cols): continue
    # try locate by id
    idcol = 'id' if 'id' in cols else ('session_id' if 'session_id' in cols else None)
    if not idcol: continue
    try:
        rows=list(cur.execute(f"SELECT * FROM {t} WHERE {idcol}=? LIMIT 5",(target,)))
    except Exception as e:
        continue
    for r in rows:
        d=dict(r)
        show={k:d[k] for k in d if k in ('id','session_id','agent_session_id','kernel_session_id','title','agent_id','status')}
        print(t, json.dumps({k:(str(v)[:60] if v is not None else None) for k,v in show.items()}, ensure_ascii=False))
con.close()
