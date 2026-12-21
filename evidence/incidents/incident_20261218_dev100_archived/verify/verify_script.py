# -*- coding: utf-8 -*-
import os
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def ro(db_path):
    return sqlite3.connect('file:' + db_path.replace('\\', '/') + '?mode=ro', uri=True)


def describe_dir(db_path, label):
    if not os.path.exists(db_path):
        print(label, 'MISSING', db_path)
        return None
    c = ro(db_path)
    live = c.execute('select count(*) from root_sessions where deleted=0').fetchone()[0]
    avail = c.execute(
        "select count(*) from root_sessions where deleted=0 and content_state='available'"
    ).fetchone()[0]
    arch = c.execute(
        "select count(*) from root_sessions where deleted=0 and content_state='archived'"
    ).fetchone()[0]
    other = c.execute(
        "select count(*) from root_sessions where deleted=0 and (content_state is null or content_state not in ('available','archived'))"
    ).fetchone()[0]
    total = c.execute('select count(*) from root_sessions').fetchone()[0]
    print(label, db_path)
    print('  live=%d available=%d archived=%d other=%d total_incl_deleted=%d' % (live, avail, arch, other, total))
    c.close()
    return db_path


# ---- default userData DB ----
default_db = r'C:\Users\jopsa\AppData\Roaming\EurekaAgent\Data\agents.db'
c = ro(default_db)
print('DEFAULT_DB', default_db)
print('  sessions_total=', c.execute('select count(*) from sessions').fetchone()[0])
rows = c.execute(
    "select workspace_key, count(*) from sessions "
    "where parent_session_id is null and (source='user' or source is null) "
    "group by workspace_key order by count(*) desc limit 10"
).fetchall()
for r in rows:
    print('  root_user_by_ws:', r)
print('  has_dev100_session_1797524921317_nf2woyn8e=',
      c.execute("select count(*) from sessions where id='session_1797524921317_nf2woyn8e'").fetchone()[0])
# check agent_session_id empty/null roots in default DB
print('  root_user_empty_kernel=',
      c.execute(
          "select count(*) from sessions where parent_session_id is null "
          "and (source='user' or source is null) "
          "and (agent_session_id is null or trim(agent_session_id)='')"
      ).fetchone()[0])
c.close()

# ---- default workspace directories ----
roots = os.listdir('D:\\')
video_dir = None
for name in roots:
    if name.startswith('\u89c6\u9891'):
        video_dir = os.path.join('D:\\', name)
        break
print('VIDEO_DIR resolved=', repr(video_dir))

default_dirs = [
    ('DIR_DEFAULT_AGENT', r'D:\eureka_agent\.eureka\sessions.index.db'),
]
if video_dir:
    default_dirs.append(('DIR_DEFAULT_VIDEO', os.path.join(video_dir, '.eureka', 'sessions.index.db')))
for label, p in default_dirs:
    describe_dir(p, label)

# ---- dev-100 scoped directories ----
dev100_dirs = [
    ('DIR_DEV100_AGENT', r'D:\eureka_agent\.eureka\instances\dev-100\sessions.index.db'),
]
if video_dir:
    dev100_dirs.append(
        ('DIR_DEV100_VIDEO', os.path.join(video_dir, '.eureka', 'instances', 'dev-100', 'sessions.index.db'))
    )
for label, p in dev100_dirs:
    if not describe_dir(p, label):
        continue
    c = ro(p)
    row = c.execute(
        "select id, coalesce(name,''), coalesce(agent_id,''), coalesce(agent_session_id,''), "
        "coalesce(content_state,''), deleted, coalesce(workspace_key,''), coalesce(created_at,''), "
        "coalesce(updated_at,'') from root_sessions "
        "where id='session_1797524921317_nf2woyn8e'"
    ).fetchall()
    print('  dev100_target_row:', row)
    arch_rows = c.execute(
        "select id, coalesce(name,''), coalesce(content_state,''), deleted, coalesce(workspace_key,'') "
        "from root_sessions where deleted=0 and content_state='archived' order by created_at desc limit 10"
    ).fetchall()
    print('  dev100_live_archived_sample:', arch_rows)
    c.close()

# ---- dev-100 isolated userData DB ----
dev100_user_db = r'D:\eureka_agent\test_reports\instances\dev-100\userData\Data\agents.db'
if os.path.exists(dev100_user_db):
    c = ro(dev100_user_db)
    print('DEV100_USERDB', dev100_user_db)
    print('  sessions_total=', c.execute('select count(*) from sessions').fetchone()[0])
    row = c.execute(
        "select id, coalesce(name,''), coalesce(agent_session_id,''), coalesce(workspace_key,''), "
        "coalesce(created_at,''), coalesce(updated_at,'') from sessions "
        "where id='session_1797524921317_nf2woyn8e'"
    ).fetchall()
    print('  dev100_target_row:', row)
    c.close()
else:
    print('DEV100_USERDB missing:', dev100_user_db)

# ---- default log evidence ----
log_path = r'C:\Users\jopsa\AppData\Roaming\EurekaAgent\logs\app.2026-12-18.log'
if os.path.exists(log_path):
    txt = open(log_path, 'r', encoding='utf-8', errors='replace').read()
    print('DEFAULT_LOG size=', len(txt))
    for pat in ['out of memory', 'OOM', 'render-process-gone', 'RangeError', 'Uncaught', 'FATAL']:
        print('  pattern', pat, '=', txt.lower().count(pat.lower()))
    print('  has_API_server_started=', 'API server started' in txt)
