import sqlite3
db = r'D:\eureka_agent\test_reports\r17\arms\clean\kernel-data-70\truth_eureka.db'
c = sqlite3.connect(db)
print("=== tables ===")
for r in c.execute("SELECT name,type FROM sqlite_master WHERE type IN ('table','view')"):
    print(r)
print("=== schema ===")
for r in c.execute("SELECT name,sql FROM sqlite_master WHERE type='table'"):
    print("---", r[0])
    print(r[1])
