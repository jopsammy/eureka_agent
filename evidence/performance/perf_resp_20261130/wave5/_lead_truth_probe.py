"""Lead read-only recon: kernel truth DB recent sessions reasoning/text timing.

Read-only (mode=ro). Locates the prokaryon truth db without relying on console
encoding of CJK dir names. Produces per-event timing relative to session.created.
"""
import sqlite3, os, json, glob

MODULES = os.path.join("D:\\", "eureka_agent", "modules")
cands = []
for name in os.listdir(MODULES):
    if "EurekaProkaryon" in name:
        for db in glob.glob(os.path.join(MODULES, name, "data", "truth_eureka*.db")):
            cands.append(db)
print("cands:", cands)
p = cands[0]
uri = "file:%s?mode=ro" % p.replace("\\", "/")
c = sqlite3.connect(uri, uri=True)
c.row_factory = sqlite3.Row
tables = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
print("tables:", tables)

# discover event table
evt_table = None
for t in tables:
    cols = [r[1] for r in c.execute("PRAGMA table_info(%s)" % t)]
    if "type" in cols and ("appended_at_ms" in cols or "appended_at" in cols or "seq" in cols):
        evt_table = t
        print("evt_table:", t, cols)
        break
if not evt_table:
    raise SystemExit("no event table")

cols = [r[1] for r in c.execute("PRAGMA table_info(%s)" % evt_table)]
tscol = "appended_at_ms" if "appended_at_ms" in cols else ("appended_at" if "appended_at" in cols else None)
print("tscol:", tscol)

# pick recent sessions by max appended
sesscol = "session_id" if "session_id" in cols else ("sessionID" if "sessionID" in cols else ("aggregate_id" if "aggregate_id" in cols else None))
print("sesscol:", sesscol)
q = "SELECT %s AS sid, MAX(%s) AS mx, COUNT(*) AS n FROM %s GROUP BY %s ORDER BY mx DESC LIMIT 8" % (sesscol, tscol, evt_table, sesscol)
rows = list(c.execute(q))
print("recent sessions:")
for r in rows:
    print(dict(r))

# inspect last 3 sessions event timeline
for r in rows[:3]:
    sid = r["sid"]
    print("\n==== session", sid)
    evs = list(c.execute("SELECT * FROM %s WHERE %s=? ORDER BY %s" % (evt_table, sesscol, tscol), (sid,)))
    base = None
    for e in evs:
        d = dict(e)
        ts = d.get(tscol)
        if base is None:
            base = ts
        rel = (ts - base) if isinstance(ts, (int, float)) else None
        typ = d.get("type")
        payload = d.get("payload") or d.get("data") or d.get("body")
        info = ""
        if isinstance(payload, str):
            try:
                pj = json.loads(payload)
            except Exception:
                pj = None
            if isinstance(pj, dict):
                keys = {}
                for k in ("text", "delta", "content", "len", "reasoning", "part_id", "message_id"):
                    if k in pj:
                        v = pj[k]
                        if isinstance(v, str) and len(v) > 40:
                            v = v[:40] + "...(len=%d)" % len(pj[k])
                        keys[k] = v
                data = pj.get("data") if isinstance(pj.get("data"), dict) else pj
                for k in ("text", "delta", "content", "len", "reasoning"):
                    if k in data:
                        v = data[k]
                        if isinstance(v, str) and len(v) > 40:
                            v = v[:40] + "...(len=%d)" % len(data[k])
                        keys[k] = v
                info = json.dumps(keys, ensure_ascii=False)[:220]
        print("  rel=%7sms seq=%-5s type=%-28s %s" % (rel, d.get("seq"), typ, info))
