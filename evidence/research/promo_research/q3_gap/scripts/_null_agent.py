# -*- coding: utf-8 -*-
import sqlite3, os
for name in ['opencode-dev.db', 'opencode.db']:
    db = os.path.expanduser('~\\.local\\share\\opencode\\' + name)
    con = sqlite3.connect('file:%s?mode=ro' % db.replace('\\', '/'), uri=True, timeout=60)
    con.execute('PRAGMA query_only=1')
    cur = con.cursor()
    q = ("SELECT count(*) FROM message m JOIN session s ON m.session_id=s.id "
         "WHERE s.parent_id IS NULL AND s.directory LIKE 'D:/eureka_agent%' "
         "AND s.agent IS NULL AND m.data LIKE '%\"role\":\"user\"%'")
    print(name, 'null-agent top-level user msgs', cur.execute(q).fetchone()[0])
    con.close()
