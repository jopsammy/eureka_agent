import sqlite3, json
db = r'D:\eureka_agent\test_reports\r17\arms\clean\kernel-data-70\truth_eureka.db'
c = sqlite3.connect(db)
print("=== distinct event types ===")
for r in c.execute("SELECT type, COUNT(*) FROM event GROUP BY type ORDER BY COUNT(*) DESC"):
    print(r)
print("\n=== aggregates (count) ===")
for r in c.execute("SELECT aggregate_id, COUNT(*) FROM event GROUP BY aggregate_id ORDER BY COUNT(*) DESC LIMIT 10"):
    print(r)
