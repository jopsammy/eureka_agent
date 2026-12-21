import sqlite3

db = sqlite3.connect(r"C:\Users\jopsa\.local\share\opencode\opencode-dev.db")
cur = db.cursor()
rows = cur.execute(
    "SELECT session_id, substr(data,1,400) FROM part WHERE data LIKE '%governance/submit%' ORDER BY time_created DESC LIMIT 6"
).fetchall()
print("=== governance/submit in parts ===")
for r in rows:
    print(r[0], "|", r[1].replace("\n", " ")[:360])
    print()

rows = cur.execute(
    "SELECT session_id, substr(data,1,320) FROM part WHERE data LIKE '%governance_submit%' AND data LIKE '%webfetch%' ORDER BY time_created DESC LIMIT 4"
).fetchall()
print("=== governance_submit+webfetch parts ===")
for r in rows:
    print(r[0], "|", r[1].replace("\n", " ")[:300])
    print()

rows = cur.execute(
    "SELECT session_id, substr(data,1,320) FROM part WHERE data LIKE '%\"tool\":\"question\"%' ORDER BY time_created DESC LIMIT 3"
).fetchall()
print("=== question tool parts ===")
for r in rows:
    print(r[0], "|", r[1].replace("\n", " ")[:300])
    print()
