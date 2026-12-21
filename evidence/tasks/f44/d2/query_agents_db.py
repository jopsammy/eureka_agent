import sqlite3, os, glob, json
base = r'D:\eureka_agent\test_reports\instances\dev-251\userData'
dbs = glob.glob(os.path.join(base, '**', '*.db'), recursive=True)
print('DBs:', dbs)
for db in dbs:
    try:
        c = sqlite3.connect(db)
        tabs = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        print('---', db, 'tables', tabs[:40])
        for t in tabs:
            if t.lower() in ('agents', 'sessions', 'agent_sessions', 'session'):
                cols = [d[1] for d in c.execute(f'PRAGMA table_info({t})')]
                print(' ', t, 'cols', cols)
                try:
                    for row in c.execute(f'SELECT * FROM {t} LIMIT 15'):
                        print('    ', row[:14])
                except Exception as e:
                    print('    row err', e)
        c.close()
    except Exception as e:
        print('ERR', db, e)
