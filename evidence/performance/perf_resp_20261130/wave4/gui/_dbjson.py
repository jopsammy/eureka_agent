import sqlite3, os, sys, json
sys.stdout.reconfigure(encoding="utf-8")
# prokaryon truth DB
p = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
print("truth db exists", os.path.exists(p))
c = sqlite3.connect(p)
tabs = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
print("tables:", tabs)
sid = "ses_ligzq5cdxbopmlr5vl4wppxq"
for t in tabs:
    try:
        cols = [r[1] for r in c.execute(f"PRAGMA table_info({t})")]
        if any('session' in col.lower() for col in cols):
            print(f"-- {t} cols: {cols}")
    except Exception:
        pass
# try common part/event tables
for t in ("part","parts","event","events","message","messages"):
    if t in tabs:
        try:
            cols=[r[1] for r in c.execute(f"PRAGMA table_info({t})")]
            print(f"=== {t} sample schema {cols}")
            q=f"SELECT * FROM {t} WHERE 1=0"
        except Exception as e:
            print(t,"err",e)
c.close()
