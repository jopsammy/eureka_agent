"""Leaf independent recon (read-only, mode=ro): kernel truth DB schema + recent session event types.
Locates prokaryon truth db without relying on CJK console encoding.
"""
import sqlite3, os, json, glob

MODULES = os.path.join("D:\\", "eureka_agent", "modules")
cands = []
for name in os.listdir(MODULES):
    if "EurekaProkaryon" in name:
        cands += glob.glob(os.path.join(MODULES, name, "data", "truth_eureka*.db"))
print("cands:", cands)
p = cands[0]
uri = "file:%s?mode=ro" % p.replace("\\", "/")
c = sqlite3.connect(uri, uri=True)
c.row_factory = sqlite3.Row
tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
print("tables:", tables)

for t in tables:
    cols = [r[1] for r in c.execute("PRAGMA table_info(%s)" % t)]
    print("  table %-24s cols=%s" % (t, cols))

# discover event table
evt = None
for t in tables:
    cols = [r[1] for r in c.execute("PRAGMA table_info(%s)" % t)]
    if "type" in cols and "aggregate_id" in cols:
        evt = t
        cols_evt = cols
        break
print("evt_table:", evt, cols_evt)

# event type distribution
print("\n=== event type counts (all) ===")
for r in c.execute("SELECT type, COUNT(*) n FROM %s GROUP BY type ORDER BY n DESC" % evt):
    print("  %-34s %s" % (r[0], r[1]))

# recent sessions
q = "SELECT aggregate_id sid, MAX(appended_at_ms) mx, COUNT(*) n FROM %s GROUP BY aggregate_id ORDER BY mx DESC LIMIT 6" % evt
rows = list(c.execute(q))
print("\n=== recent sessions ===")
for r in rows:
    print(dict(r))

# sample one reasoning-ish event from newest session to learn payload shape
if rows:
    sid = rows[0]["sid"]
    print("\n=== newest session %s distinct types ===" % sid)
    for r in c.execute("SELECT type, COUNT(*) n, MIN(appended_at_ms) a, MAX(appended_at_ms) b FROM %s WHERE aggregate_id=? GROUP BY type ORDER BY a" % evt, (sid,)):
        print("  %-34s n=%-4s span=%s..%s" % (r[0], r[1], r[2], r[3]))
    print("\n=== first 3 data samples per type (truncated) ===")
    seen = {}
    for e in c.execute("SELECT type, data, appended_at_ms, seq FROM %s WHERE aggregate_id=? ORDER BY appended_at_ms" % evt, (sid,)):
        t = e["type"]
        seen.setdefault(t, 0)
        if seen[t] < 2:
            seen[t] += 1
            d = e["data"]
            try:
                dj = json.loads(d) if isinstance(d, str) else d
                s = json.dumps(dj, ensure_ascii=False)
            except Exception:
                s = str(d)
            print("  [%s] %s" % (t, s[:400]))
