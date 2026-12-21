import sqlite3, os, sys, json
sys.stdout.reconfigure(encoding="utf-8")
p = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
c = sqlite3.connect(p)
rows = list(c.execute("SELECT type, aggregate_id, appended_at_ms, substr(data,1,120) FROM event ORDER BY appended_at_ms DESC LIMIT 60"))
rows = rows[::-1]
if not rows:
    print("no events"); sys.exit()
t0 = rows[0][2]
print(f"{'t_ms':>8} {'type':<28} agg")
for typ, agg, ts, data in rows:
    print(f"{ts-t0:>8} {typ:<28} {agg}  {data[:80]}")
c.close()
