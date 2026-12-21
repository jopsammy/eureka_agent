import sqlite3, os, sys
sys.stdout.reconfigure(encoding='utf-8')
p = os.path.expandvars(r'%APPDATA%\CherryStudioDev\Data\agents.db')
c = sqlite3.connect(p)
print(c.execute("select name from sqlite_master where type='table'").fetchall())
for t in ('sessions','session'):
    try:
        print(t, c.execute(f'select count(*) from {t}').fetchone())
    except Exception as e:
        print(t, e)
for r in c.execute("select id,name,created_at,updated_at from sessions order by rowid desc limit 5"):
    print(r)
