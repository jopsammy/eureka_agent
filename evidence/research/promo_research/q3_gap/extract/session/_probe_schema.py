# -*- coding: utf-8 -*-
"""Read-only bounded schema/index probe for session extraction."""
import sqlite3, os

DBS = [
    os.path.expanduser(r'~\.local\share\opencode\opencode-dev.db'),
    os.path.expanduser(r'~\.local\share\opencode\opencode.db'),
]

def ro(path):
    uri = 'file:%s?mode=ro' % path.replace('\\', '/')
    con = sqlite3.connect(uri, uri=True, timeout=20)
    con.execute('PRAGMA query_only=1')
    con.execute('PRAGMA busy_timeout=20000')
    return con

for path in DBS:
    print('=====', os.path.basename(path), round(os.path.getsize(path)/1e9, 2), 'GB')
    con = ro(path); cur = con.cursor()
    for t in ('session', 'message', 'part'):
        print('-- table', t)
        try:
            for r in cur.execute('PRAGMA table_info(%s)' % t):
                print('   ', r[1], r[2])
        except Exception as e:
            print('   ERR', e)
        try:
            print('   indexes:', [ (r[1], r[3]) for r in cur.execute('PRAGMA index_list(%s)' % t) ])
        except Exception as e:
            print('   IDX ERR', e)
    # message data sample shape
    print('-- message sample')
    for r in cur.execute("SELECT session_id, substr(data,1,260) FROM message WHERE data LIKE '%\"role\":\"user\"%' LIMIT 2"):
        print('   ', r)
    con.close()
