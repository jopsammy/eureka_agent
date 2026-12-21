import sqlite3, os, glob, json
cands = [
    r'D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db',
]
cands += glob.glob(r'D:\eureka_agent\modules\模块i_EurekaProkaryon\**\*.db', recursive=True)
seen = set()
for db in cands:
    if db in seen or not os.path.exists(db):
        continue
    seen.add(db)
    try:
        c = sqlite3.connect('file:' + db + '?mode=ro', uri=True)
        tabs = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        print('---', db, 'tables', tabs)
        for t in tabs:
            cols = [d[1] for d in c.execute(f'PRAGMA table_info({t})')]
            print('  ', t, cols)
        c.close()
    except Exception as e:
        print('ERR', db, e)
