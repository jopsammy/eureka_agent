import sqlite3

p = r"D:\eureka_agent\test_reports\instances\dev-22\userData\Data\agents.db"
c = sqlite3.connect(p)
tables = [r[0] for r in c.execute("select name from sqlite_master where type='table'")]
print(tables)
for t in tables:
    cols = [r[1] for r in c.execute(f"pragma table_info({t})")]
    if any(("provider" in x.lower() or "key" in x.lower() or "setting" in x.lower()) for x in cols):
        print(t, cols)
