import sqlite3, os, json, sys
sys.stdout.reconfigure(encoding='utf-8')
p = os.path.expandvars(r'%APPDATA%\CherryStudioDev\Data\agents.db')
c = sqlite3.connect(p)
for r in c.execute("select id,name,created_at,updated_at,configuration from sessions where id='session_1792891303449_arjqk9cvs'"):
    print(r[:4])
    print(str(r[4])[:800])
