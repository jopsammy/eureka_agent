import sqlite3
con = sqlite3.connect('file:D:/eureka_agent/modules/模块i_EurekaProkaryon/data/truth_eureka.db?mode=ro', uri=True)
print("TABLES:", [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")])
print("EVENT COLS:", [r[1] for r in con.execute("PRAGMA table_info(event)")])
for r in con.execute("SELECT * FROM event ORDER BY rowid DESC LIMIT 2"):
    print("SAMPLE:", str(r)[:300])
