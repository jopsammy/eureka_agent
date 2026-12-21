# -*- coding: utf-8 -*-
"""Count explicit question-tool parts and permission rows (read-only, bounded)."""
import sqlite3, os

for name in ['opencode-dev.db', 'opencode.db']:
    db = os.path.expanduser('~\\.local\\share\\opencode\\' + name)
    con = sqlite3.connect('file:%s?mode=ro' % db.replace('\\', '/'), uri=True, timeout=120)
    con.execute('PRAGMA query_only=1')
    con.execute('PRAGMA busy_timeout=120000')
    cur = con.cursor()
    print('==', name)
    try:
        q = ("SELECT count(*) FROM part p JOIN session s ON p.session_id=s.id "
             "WHERE s.directory LIKE 'D:/eureka_agent%' AND p.data LIKE '%\"tool\":\"question\"%'")
        print('question tool parts:', cur.execute(q).fetchone()[0])
    except Exception as e:
        print('q err', repr(e))
    try:
        q2 = ("SELECT count(*) FROM part p JOIN session s ON p.session_id=s.id "
              "WHERE s.directory LIKE 'D:/eureka_agent%' AND p.data LIKE '%governance_submit%'")
        print('governance_submit parts:', cur.execute(q2).fetchone()[0])
    except Exception as e:
        print('q2 err', repr(e))
    try:
        print('permission rows total:', cur.execute('SELECT count(*) FROM permission').fetchone()[0])
        for r in cur.execute("SELECT action, count(*) FROM permission GROUP BY action ORDER BY 2 DESC LIMIT 10"):
            print('   perm', r)
    except Exception as e:
        print('perm err', repr(e))
    con.close()
