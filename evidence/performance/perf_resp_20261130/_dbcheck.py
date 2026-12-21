# -*- coding: utf-8 -*-
import sqlite3, json, os, time
db = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
c = sqlite3.connect("file:%s?mode=ro" % db.replace(os.sep, "/"), uri=True)
now = time.time() * 1000.0
print("now_ms=", round(now), " (max appended_at below)")
rows = c.execute("SELECT aggregate_id,seq,type,data,appended_at_ms FROM event ORDER BY appended_at_ms DESC LIMIT 60").fetchall()
print("--- most recent 60 events by wallclock ---")
for agg, seq, t, data, ap in rows:
    age_s = round((now - ap) / 1000.0, 1) if ap else None
    print("  age_s=%s agg=%s seq=%s type=%s" % (age_s, str(agg)[:30], seq, t))
# find the most recent 6 sessions, dump their events
print("--- most recent sessions (by max appended) + events ---")
sess = {}
for agg, seq, t, data, ap in c.execute("SELECT aggregate_id,seq,type,data,appended_at_ms FROM event ORDER BY appended_at_ms DESC LIMIT 400"):
    sess.setdefault(agg, []).append((seq, t, data, ap))
for agg in list(sess)[:6]:
    evs = sorted(sess[agg], key=lambda x: x[3] or 0)
    print("SESSION", agg, "n_events_recent=", len(evs))
    for seq, t, data, ap in evs:
        extra = ""
        if t in ("session.terminal", "message.assistant"):
            try:
                d = json.loads(data); dd = d.get("data", d)
                extra = json.dumps(dd, ensure_ascii=False)[:300]
            except Exception:
                extra = str(data)[:120]
        print("    seq=%s %s %s" % (seq, t, extra))
