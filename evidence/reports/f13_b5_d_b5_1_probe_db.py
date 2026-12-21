# -*- coding: utf-8 -*-
"""D-B5-1 归因探针：agents.db sessions 表 id 形态映射反查（独立反查基线③）。"""
import sqlite3

con = sqlite3.connect(r'C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db')
con.row_factory = sqlite3.Row

print('--- rows with agent_session_id = ses_f3347e160ffe8lyWqw2bAAZaK6:')
for r in con.execute(
    "select id, name, agent_session_id, parent_session_id, updated_at "
    "from sessions where agent_session_id='ses_f3347e160ffe8lyWqw2bAAZaK6'"):
    print(dict(r))

print('--- row id = session_1790141007255_ulhti3qwq:')
for r in con.execute(
    "select id, name, agent_session_id, parent_session_id, updated_at "
    "from sessions where id='session_1790141007255_ulhti3qwq'"):
    print(dict(r))

print('--- recent 10 sessions by updated_at:')
for r in con.execute(
    'select id, name, agent_session_id, parent_session_id, updated_at '
    'from sessions order by updated_at desc limit 10'):
    print(dict(r))

con.close()
