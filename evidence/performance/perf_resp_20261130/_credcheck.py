# -*- coding: utf-8 -*-
import sqlite3, json, time
db = r"D:/eureka_agent/modules/模块i_EurekaProkaryon/data/truth_eureka.db"
c = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
now = time.time() * 1000.0
rows = c.execute("SELECT aggregate_id,data,appended_at_ms FROM event WHERE type='session.terminal' ORDER BY appended_at_ms DESC LIMIT 15").fetchall()
print("now_ms=", round(now))
cm = 0
for agg, data, ap in rows:
    try:
        d = json.loads(data); dd = d.get("data", d)
    except Exception:
        dd = {}
    age = round((now - ap) / 1000.0, 0) if ap else None
    cause = dd.get("cause"); err = dd.get("error_code")
    if cause == "model_credential_missing" or err == "model_credential_missing":
        cm += 1
    print("age_s=%s agg=%s cause=%s err=%s" % (age, str(agg)[:26], cause, err))
print("credential_missing_in_last15=", cm)
