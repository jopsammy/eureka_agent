import sqlite3, os, sys
sys.stdout.reconfigure(encoding="utf-8")
p = os.path.join(os.environ["APPDATA"], "EurekaAgentDev", "Data", "agents.db")
print("path", p, "exists", os.path.exists(p))
c = sqlite3.connect(p)
print("--- tables ---")
for t in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
    print(t[0])
print("--- agents columns ---")
try:
    cols = [r[1] for r in c.execute("PRAGMA table_info(agents)")]
    print(cols)
    print("--- agents rows ---")
    for r in c.execute("SELECT id, name FROM agents LIMIT 10"):
        print(r)
except Exception as e:
    print("agents err", e)
