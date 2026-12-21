# -*- coding: utf-8 -*-
"""Inspect opencode sqlite schema (read-only, bounded)."""
import sqlite3, os, json, sys

DBS = [
    os.path.expanduser(r'~\.local\share\opencode\opencode-dev.db'),
    os.path.expanduser(r'~\.local\share\opencode\opencode.db'),
]

def ro(path):
    uri = 'file:%s?mode=ro' % path.replace('\\', '/')
    con = sqlite3.connect(uri, uri=True, timeout=20)
    con.execute('PRAGMA query_only=1')
    return con

for path in DBS:
    print('=====', path, os.path.getsize(path) / 1e9, 'GB')
    con = ro(path)
    cur = con.cursor()
    tabs = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    print('tables:', tabs)
    for t in tabs:
        try:
            cols = [r[1] for r in cur.execute('PRAGMA table_info(%s)' % t)]
            print('  %-24s %s' % (t, cols))
        except Exception as e:
            print('  ', t, 'ERR', e)
    con.close()
