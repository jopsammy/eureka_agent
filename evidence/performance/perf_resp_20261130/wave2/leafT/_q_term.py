import sqlite3, json
c = sqlite3.connect("file:D:/eureka_agent/modules/模块i_EurekaProkaryon/data/truth_eureka.db?mode=ro", uri=True)
from collections import Counter
cnt = Counter()
for r in c.execute("SELECT data FROM event WHERE type='session.terminal' ORDER BY seq DESC LIMIT 400"):
    try:
        d = json.loads(r[0] or "{}")
    except Exception:
        d = {}
    cnt[d.get("reason")] += 1
print("terminal reasons:", dict(cnt))
