import os, glob, sqlite3, sys
sys.stdout.reconfigure(encoding='utf-8')
needle = 'session_1792891303449_arjqk9cvs'
roots = [os.path.expandvars(r'%APPDATA%\CherryStudioDev'), r'D:\eureka_agent\test_reports\instances']
for root in roots:
    for p in glob.glob(root + '/**/*.db', recursive=True):
        try:
            c = sqlite3.connect(p)
            for t in ('sessions',):
                try:
                    row = c.execute(f"select id,name,created_at,updated_at from {t} where id=?", (needle,)).fetchone()
                    if row:
                        print('FOUND', p, row)
                except Exception:
                    pass
            c.close()
        except Exception:
            pass
print('done')
