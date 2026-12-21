# -*- coding: utf-8 -*-
"""E24 独立源勘察：内核自有存储 opencode-dev.db 结构 + 事件窗内会话/消息时序。
只读（mode=ro），不修改任何内核数据。"""
import sqlite3, json, sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
DB = r'C:/Users/jopsa/.local/share/opencode/opencode-dev.db'
OUT = Path(r'd:\eureka_agent\evidence\T9N\e24\e24_kernel_db_probe.json')

con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
cur = con.cursor()
tables = [r[0] for r in cur.execute("select name from sqlite_master where type='table' order by name")]
out = {'db': DB, 'tables': tables, 'schema': {}, 'counts': {}}
for t in tables:
    try:
        cols = cur.execute(f'PRAGMA table_info("{t}")').fetchall()
        out['schema'][t] = [{'cid': c[0], 'name': c[1], 'type': c[2], 'notnull': c[3], 'pk': c[5]} for c in cols]
        out['counts'][t] = cur.execute(f'select count(*) from "{t}"').fetchone()[0]
    except Exception as e:
        out['schema'][t] = f'ERR {e}'

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'tables': tables, 'counts': out['counts']}, ensure_ascii=False, indent=2))
