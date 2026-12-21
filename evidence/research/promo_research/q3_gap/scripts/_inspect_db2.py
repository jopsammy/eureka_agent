# -*- coding: utf-8 -*-
"""Inspect projects/sessions/message shape (read-only, bounded)."""
import sqlite3, os, json

DB = os.path.expanduser(r'~\.local\share\opencode\opencode.db')

def ro(path):
    con = sqlite3.connect('file:%s?mode=ro' % path.replace('\\', '/'), uri=True, timeout=30)
    con.execute('PRAGMA query_only=1')
    return con

con = ro(DB); cur = con.cursor()
print('--- projects ---')
for r in cur.execute('SELECT id, name, worktree, time_created FROM project ORDER BY time_created'):
    print(r)
print('--- sessions by agent (top) ---')
for r in cur.execute('SELECT agent, count(*) FROM session GROUP BY agent ORDER BY 2 DESC LIMIT 20'):
    print(r)
print('--- sessions by directory (top) ---')
for r in cur.execute('SELECT directory, count(*) FROM session GROUP BY directory ORDER BY 2 DESC LIMIT 20'):
    print(r)
print('--- session time range ---')
for r in cur.execute('SELECT min(time_created), max(time_created) FROM session'):
    print(r)
print('--- message sample ---')
for r in cur.execute('SELECT id, session_id, time_created, substr(data,1,400) FROM message LIMIT 3'):
    print(r)
print('--- session_message sample ---')
for r in cur.execute('SELECT id, session_id, type, seq, substr(data,1,300) FROM session_message LIMIT 5'):
    print(r)
print('--- session_input sample ---')
for r in cur.execute('SELECT id, session_id, delivery, substr(prompt,1,200), time_created FROM session_input LIMIT 8'):
    print(r)
print('--- session_input count by delivery ---')
for r in cur.execute('SELECT delivery, count(*) FROM session_input GROUP BY delivery'):
    print(r)
con.close()
