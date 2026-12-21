import sqlite3, json
DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
c = sqlite3.connect("file:%s?mode=ro" % DB.replace("\\", "/"), uri=True)
for sid in ("ses_gokixvnami5kqmlxevxt2ri6", "ses_djhb24uvtwne6of5npfdumu3"):
    rows = c.execute("select seq,type,data,appended_at_ms from event where aggregate_id=? order by seq",
                     (sid,)).fetchall()
    print("\nSESSION", sid)
    t0 = None
    for seq, typ, data, ts in rows:
        d = json.loads(data) if data else {}
        if t0 is None:
            t0 = ts
        rel = round(ts - t0, 1)
        extra = ""
        if typ == "message.assistant":
            extra = " ttft=%s lat=%s chunks=%s usage=%s textlen=%s" % (
                d.get("ttft_ms"), d.get("latency_ms"), d.get("chunks"),
                json.dumps(d.get("usage")), len(d.get("text") or ""))
        if typ == "session.terminal":
            extra = " cause=%s err=%s" % (d.get("cause"), d.get("error_code"))
        tl = ""
        if typ in ("part.text", "part.text.started", "part.text.delta", "part.text.ended", "part.reasoning"):
            tl = " len=%s" % len(d.get("text") or "")
        print("  seq", seq, typ, "appended+%sms" % rel, extra + tl)
c.close()
