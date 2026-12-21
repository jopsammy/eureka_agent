# -*- coding: utf-8 -*-
import os
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')


def ro(p):
    return sqlite3.connect('file:' + p.replace('\\', '/') + '?mode=ro', uri=True)


c = ro(r'D:\eureka_agent\test_reports\instances\dev-100\userData\Data\agents.db')
print('DEV100_USERDB root_user_by_ws:')
for r in c.execute(
    "select workspace_key, count(*) from sessions where parent_session_id is null "
    "and (source='user' or source is null) group by workspace_key order by count(*) desc limit 10"
).fetchall():
    print('  ', r)
print('DEV100 target row (id,name,ks,wk,paths,updated):')
for r in c.execute(
    "select id, name, agent_session_id, workspace_key, accessible_paths, updated_at from sessions "
    "where id='session_1797524921317_nf2woyn8e'"
).fetchall():
    print('  ', r)
c.close()

c = ro(r'D:\eureka_agent\.eureka\sessions.index.db')
print('DEFAULT_DIR by_ws:')
for r in c.execute(
    "select workspace_key, count(*), sum(case when content_state='available' then 1 else 0 end), "
    "sum(case when content_state='archived' then 1 else 0 end) from root_sessions where deleted=0 "
    "group by workspace_key order by count(*) desc limit 8"
).fetchall():
    print('  ', r)
c.close()

# dev-100 scoped dir full rows
c = ro(r'D:\eureka_agent\.eureka\instances\dev-100\sessions.index.db')
print('DEV100_AGENT_DIR full rows:')
for r in c.execute(
    "select id, name, agent_session_id, workspace_key, content_state, deleted, created_at, updated_at "
    "from root_sessions"
).fetchall():
    print('  ', r)
c.close()
