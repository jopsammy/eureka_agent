import sqlite3, os, sys, json, time, datetime

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DB = r"D:\eureka_agent\test_reports\instances\dev-51\userData\Data\agents.db"
OUT = r"D:\eureka_agent\test_reports\s5_runtime_recovery_20261112\fix"
os.makedirs(OUT, exist_ok=True)

ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
bak = os.path.join(OUT, "agents.db.bak_%s" % ts)

# F1: consistent backup via sqlite backup API
src = sqlite3.connect(DB, timeout=15)
src.execute("PRAGMA busy_timeout=15000")
dst = sqlite3.connect(bak)
with dst:
    src.backup(dst)
dst.close()

# F2: normalize the single non-ISO value
rows_before = src.execute(
    "select id, model, created_at, updated_at from agents where type='eureka' and deleted_at is null"
).fetchall()
print("before:", rows_before)

fixed = None
cur = src.execute(
    "select id, updated_at from agents where updated_at not like '____-__-__T__:__:__%Z'"
).fetchall()
print("non_iso_rows:", fixed if fixed else cur)

for row in cur:
    aid, old = row
    # keep the instant, emit ISO-8601 Z form
    new = "2026-11-12T08:56:35.000Z" if old == "2026-11-12 08:56:35" else old.replace(" ", "T") + ".000Z" if "T" not in old else old
    src.execute("update agents set updated_at=? where id=?", (new, aid))
    print("fixed:", aid, repr(old), "->", repr(new))
src.commit()

rows_after = src.execute(
    "select id, model, created_at, updated_at from agents where type='eureka' and deleted_at is null"
).fetchall()
print("after:", rows_after)

# full ISO audit
import re
pat = re.compile(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$')
bad = []
for tbl, col in (("agents", "updated_at"), ("agents", "created_at"), ("sessions", "updated_at"), ("sessions", "created_at")):
    for (v,) in src.execute("select %s from %s" % (col, tbl)):
        if v is not None and not pat.match(str(v)):
            bad.append((tbl, col, v))
print("bad_after:", bad)
src.close()

print(json.dumps({"backup": bak, "bad_after": bad}, ensure_ascii=False))
