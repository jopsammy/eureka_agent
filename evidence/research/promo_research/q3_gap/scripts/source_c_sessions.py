# -*- coding: utf-8 -*-
"""Source C: session DB human-instruction counts (read-only, bounded).

Counts top-level (parent_id IS NULL) sessions under D:/eureka_agent and their
role=user messages. Child-session 'user' rows are agent prompts, not human.
"""
import sqlite3, os, json, datetime

DBS = [
    ('opencode.db', os.path.expanduser(r'~\.local\share\opencode\opencode.db')),
    ('opencode-dev.db', os.path.expanduser(r'~\.local\share\opencode\opencode-dev.db')),
]

def ro(path):
    con = sqlite3.connect('file:%s?mode=ro' % path.replace('\\', '/'), uri=True, timeout=60)
    con.execute('PRAGMA query_only=1')
    con.execute('PRAGMA busy_timeout=60000')
    return con

def ts(ms):
    try:
        return datetime.datetime.utcfromtimestamp(ms / 1000).isoformat()
    except Exception:
        return None

for name, path in DBS:
    print('=====', name, round(os.path.getsize(path) / 1e9, 2), 'GB')
    con = ro(path); cur = con.cursor()
    try:
        print('project dirs:')
        for r in cur.execute("SELECT directory, count(*) FROM session GROUP BY directory ORDER BY 2 DESC LIMIT 8"):
            print('   ', r)
        print('top-level sessions in D:/eureka_agent:')
        for r in cur.execute("SELECT agent, count(*) FROM session WHERE parent_id IS NULL AND directory LIKE 'D:/eureka_agent%' GROUP BY agent ORDER BY 2 DESC LIMIT 15"):
            print('   ', r)
        n_top = cur.execute("SELECT count(*) FROM session WHERE parent_id IS NULL AND directory LIKE 'D:/eureka_agent%'").fetchone()[0]
        n_all = cur.execute("SELECT count(*) FROM session WHERE directory LIKE 'D:/eureka_agent%'").fetchone()[0]
        n_child = cur.execute("SELECT count(*) FROM session WHERE parent_id IS NOT NULL AND directory LIKE 'D:/eureka_agent%'").fetchone()[0]
        print('sessions top=%d child=%d all=%d' % (n_top, n_child, n_all))
        mn, mx = cur.execute("SELECT min(time_created), max(time_created) FROM session WHERE directory LIKE 'D:/eureka_agent%'").fetchone()
        print('time range', ts(mn), '->', ts(mx))
        # user messages: top-level only
        q = ("SELECT count(*) FROM message m JOIN session s ON m.session_id=s.id "
             "WHERE s.parent_id IS NULL AND s.directory LIKE 'D:/eureka_agent%' "
             "AND m.data LIKE '%\"role\":\"user\"%'")
        print('user-role messages (top-level):', cur.execute(q).fetchone()[0])
        q2 = ("SELECT count(*) FROM message m JOIN session s ON m.session_id=s.id "
              "WHERE s.directory LIKE 'D:/eureka_agent%' "
              "AND m.data LIKE '%\"role\":\"user\"%'")
        print('user-role messages (all incl child):', cur.execute(q2).fetchone()[0])
    except Exception as e:
        print('ERR', repr(e))
    con.close()
