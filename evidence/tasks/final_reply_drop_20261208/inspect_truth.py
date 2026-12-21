import sqlite3, json, sys
p = r'D:/eureka_agent/modules/模块i_EurekaProkaryon/data/truth_eureka.db'
c = sqlite3.connect('file:' + p + '?mode=ro', uri=True)
print('=== tables ===')
tables = [r[0] for r in c.execute("select name from sqlite_master where type='table' order by name")]
for n in tables:
    cols = [r[1] for r in c.execute('PRAGMA table_info("%s")' % n)]
    print(n, '|', cols)
print('\n=== tables with seq-like column ===')
for n in tables:
    cols = [r[1] for r in c.execute('PRAGMA table_info("%s")' % n)]
    low = [x.lower() for x in cols]
    if any('seq' in x for x in low) or 'session_id' in low or 'sessionid' in low:
        print(n, '|', cols)
