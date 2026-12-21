import os
import sqlite3
import sys
import datetime

sys.stdout.reconfigure(encoding='utf-8')

paths = [
    r'D:\视频与音乐产出模块\.eureka\sessions.index.db',
    r'D:\eureka_agent\.eureka\sessions.index.db',
]

for p in paths:
    print('===', p)
    for suffix in ['', '-wal', '-shm']:
        fp = p + suffix
        if os.path.exists(fp):
            s = os.stat(fp)
            print(' file', suffix or '(main)', s.st_size, datetime.datetime.fromtimestamp(s.st_mtime).strftime('%Y-%m-%d %H:%M:%S'))
    c = sqlite3.connect('file:' + p.replace('\\', '/') + '?mode=ro', uri=True, timeout=5)
    cols = [r[1] for r in c.execute('PRAGMA table_info(root_sessions)')]
    print(' cols', cols)
    def q(sql):
        return c.execute(sql).fetchone()[0]
    print(' total', q('SELECT COUNT(*) FROM root_sessions'))
    print(' deleted=0', q('SELECT COUNT(*) FROM root_sessions WHERE deleted=0'))
    print(' parent null', q('SELECT COUNT(*) FROM root_sessions WHERE parent_session_id IS NULL'))
    print(' deleted=0 parent null', q('SELECT COUNT(*) FROM root_sessions WHERE deleted=0 AND parent_session_id IS NULL'))
    print(' deleted=0 parent null source user', q("SELECT COUNT(*) FROM root_sessions WHERE deleted=0 AND parent_session_id IS NULL AND source='user'"))
    print(' deleted=0 parent null source user|null', q("SELECT COUNT(*) FROM root_sessions WHERE deleted=0 AND parent_session_id IS NULL AND (source='user' OR source IS NULL)"))
    print(' deleted=0 parent null source user nullkernel', q("SELECT COUNT(*) FROM root_sessions WHERE deleted=0 AND parent_session_id IS NULL AND source='user' AND (agent_session_id IS NULL OR TRIM(agent_session_id)='')"))
    print(' deleted=0 parent null source user|null nullkernel', q("SELECT COUNT(*) FROM root_sessions WHERE deleted=0 AND parent_session_id IS NULL AND (source='user' OR source IS NULL) AND (agent_session_id IS NULL OR TRIM(agent_session_id)='')"))
    try:
        print(' max created', q('SELECT MAX(created_at) FROM root_sessions'), 'max updated', q('SELECT MAX(updated_at) FROM root_sessions'))
    except Exception as e:
        print(' max err', e)
    c.close()

# default agents.db: inspect recent activity
p = r'C:\Users\jopsa\AppData\Roaming\EurekaAgent\Data\agents.db'
print('===', p)
c = sqlite3.connect('file:' + p.replace('\\', '/') + '?mode=ro', uri=True, timeout=5)
tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
for t in ['sessions', 'session_messages', 'messages']:
    if t in tables:
        cols = [r[1] for r in c.execute(f'PRAGMA table_info({t})')]
        print(' table', t, 'rows', c.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0], 'cols', cols[:20])
if 'sessions' in tables:
    print(' max sessions updated_at', c.execute('SELECT MAX(updated_at) FROM sessions').fetchone()[0])
    try:
        print(' max sessions created_at', c.execute('SELECT MAX(created_at) FROM sessions').fetchone()[0])
    except Exception as e:
        print(e)
if 'session_messages' in tables:
    try:
        cols = [r[1] for r in c.execute('PRAGMA table_info(session_messages)')]
        if 'created_at' in cols:
            print(' max session_messages created_at', c.execute('SELECT MAX(created_at) FROM session_messages').fetchone()[0])
    except Exception as e:
        print('msg err', e)
c.close()
