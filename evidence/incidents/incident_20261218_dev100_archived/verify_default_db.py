# -*- coding: utf-8 -*-
import os
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

default_db = r'C:\Users\jopsa\AppData\Roaming\EurekaAgent\Data\agents.db'
c = sqlite3.connect('file:' + default_db + '?mode=ro', uri=True)
print('DB path:', default_db)
print('sessions_total=', c.execute('select count(*) from sessions').fetchone()[0])
rows = c.execute(
    "select workspace_key, count(*) from sessions "
    "where parent_session_id is null and (source='user' or source is null) "
    "group by workspace_key order by count(*) desc limit 8"
).fetchall()
for r in rows:
    print('DB root_user_by_workspace:', r)
print('has_dev100_session_in_default_db=',
      c.execute("select count(*) from sessions where id='session_1797524921317_nf2woyn8e'").fetchone()[0])
print('dev100_marker_rows=',
      c.execute("select count(*) from sessions where agent_session_id='' and name like '%sol%'").fetchone()[0])
c.close()

for wp in [r'D:\视频与音乐产出模块', r'D:\eureka_agent']:
    d = os.path.join(wp, '.eureka', 'sessions.index.db')
    if not os.path.exists(d):
        print('DIR missing:', d)
        continue
    k = sqlite3.connect('file:' + d + '?mode=ro', uri=True)
    live = k.execute('select count(*) from root_sessions where deleted=0').fetchone()[0]
    avail = k.execute(
        "select count(*) from root_sessions where deleted=0 and content_state='available'"
    ).fetchone()[0]
    arch = k.execute(
        "select count(*) from root_sessions where deleted=0 and content_state='archived'"
    ).fetchone()[0]
    total = k.execute('select count(*) from root_sessions').fetchone()[0]
    print('DIR', d, 'live=', live, 'available=', avail, 'archived=', arch, 'total_incl_deleted=', total)
    for r in k.execute(
        "select coalesce(agent_id,''), count(*) from root_sessions where deleted=0 group by agent_id"
    ).fetchall():
        print('   DIR live_by_agent:', r)
    k.close()
