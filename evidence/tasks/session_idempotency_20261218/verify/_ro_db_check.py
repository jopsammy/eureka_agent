import os
import sqlite3
import sys
import datetime

sys.stdout.reconfigure(encoding='utf-8')

paths = [
    r'D:\视频与音乐产出模块\.eureka\sessions.index.db',
    r'D:\eureka_agent\.eureka\sessions.index.db',
    r'C:\Users\jopsa\AppData\Roaming\EurekaAgent\Data\agents.db',
]

for p in paths:
    print('===', p, 'exists', os.path.exists(p))
    if not os.path.exists(p):
        continue
    st = os.stat(p)
    print('size', st.st_size, 'mtime', datetime.datetime.fromtimestamp(st.st_mtime).strftime('%Y-%m-%d %H:%M:%S'))
    try:
        c = sqlite3.connect('file:' + p.replace('\\', '/') + '?mode=ro', uri=True, timeout=5)
        tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        if 'root_sessions' in tables:
            total = c.execute('SELECT COUNT(*) FROM root_sessions').fetchone()[0]
            live = c.execute("SELECT COUNT(*) FROM root_sessions WHERE deleted=0 AND parent_session_id IS NULL AND source='user'").fetchone()[0]
            nullk = c.execute("SELECT COUNT(*) FROM root_sessions WHERE deleted=0 AND parent_session_id IS NULL AND source='user' AND (agent_session_id IS NULL OR TRIM(agent_session_id)='')").fetchone()[0]
            dup = c.execute("SELECT COUNT(*) FROM (SELECT agent_session_id FROM root_sessions WHERE deleted=0 AND parent_session_id IS NULL AND source='user' AND agent_session_id IS NOT NULL AND TRIM(agent_session_id)<>'' GROUP BY workspace_key, agent_session_id HAVING COUNT(*)>1)").fetchone()[0]
            print('root_sessions total', total, 'live_roots', live, 'null_kernel_live', nullk, 'dup_kernel_groups', dup)
        if 'sessions' in tables:
            total = c.execute('SELECT COUNT(*) FROM sessions').fetchone()[0]
            roots = c.execute('SELECT COUNT(*) FROM sessions WHERE parent_session_id IS NULL').fetchone()[0]
            nullk = c.execute("SELECT COUNT(*) FROM sessions WHERE parent_session_id IS NULL AND (agent_session_id IS NULL OR TRIM(agent_session_id)='')").fetchone()[0]
            print('sessions total', total, 'root_rows', roots, 'null_kernel_root', nullk)
        c.close()
    except Exception as e:
        print('ERR', type(e).__name__, e)
