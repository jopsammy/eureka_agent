# -*- coding: utf-8 -*-
"""批5取证：cherry agents.db sessions 表 vs 核侧会话真值对账。"""
import sqlite3

con = sqlite3.connect(r'C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db')
cur = con.cursor()

print('== 今晚三个会话（GN-004 / Geass / 23:12 子会话）在 cherry sessions 表 ==')
q = ("select id,name,agent_session_id,parent_session_id,updated_at from sessions "
     "where agent_session_id like ? or agent_session_id like ? or agent_session_id like ? "
     "or name like ? or name like ? or name like ? order by updated_at desc limit 15")
rows = cur.execute(q, ('%f3b84bab3ffe%', '%f3b8251e9ffe%', '%f3b7f4b48ffe%',
                       '%GN-004%', '%Geass%', '%Homura%')).fetchall()
for r in rows:
    print(' ', str(r[2])[:34], '|', str(r[1])[:26], '| parent:', str(r[3])[:34], '| upd:', str(r[4])[:19])

print('== 统计 ==')
print('  sessions 总行数:', cur.execute('select count(*) from sessions').fetchone()[0])
print('  agent_session_id 空串行:', cur.execute("select count(*) from sessions where agent_session_id=''").fetchone()[0])
print('  agent_session_id NULL 行:', cur.execute('select count(*) from sessions where agent_session_id is null').fetchone()[0])

print('== 空串行样例（谁写进去的）==')
for r in cur.execute("select id,name,parent_session_id,updated_at from sessions where agent_session_id='' limit 5").fetchall():
    print(' ', str(r[0])[:12], '|', str(r[1])[:30], '| parent:', str(r[2])[:12], '| upd:', str(r[3])[:19])

print('== 今晚 22:40 后新建/更新的行 ==')
for r in cur.execute("select name,agent_session_id,parent_session_id,updated_at from sessions where updated_at >= '2026-09-21T22:40' order by updated_at").fetchall():
    print(' ', str(r[1])[:34], '|', str(r[0])[:26], '| parent:', str(r[2])[:12], '| upd:', str(r[3])[:19])
