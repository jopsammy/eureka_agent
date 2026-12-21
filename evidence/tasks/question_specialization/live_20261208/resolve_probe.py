import json, time, sqlite3, urllib.request, urllib.error, glob, os

BRIDGE = "http://127.0.0.1:8770"
DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
SID = "ses_6y5rwvay22yskfpysfpwldl4"
OUT = r"D:\eureka_agent\test_reports\question_specialization\live_20261208\delayed_reply_evidence.json"
MIN_WAIT_S = 78.0  # target total wait from asked

def http_post(path, body, timeout=30):
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(BRIDGE + path, data=data, method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"

def http_get(url, timeout=10):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"

def db():
    c = sqlite3.connect(DB, timeout=10); c.row_factory = sqlite3.Row; return c

def events_since(sid, seq):
    c = db()
    rows = c.execute("SELECT seq,type,data,appended_at_ms FROM event WHERE aggregate_id=? AND seq>? ORDER BY seq",
                     (sid, seq)).fetchall()
    c.close()
    return [dict(r) for r in rows]

def rm_rows(sid):
    c = db()
    out = {}
    for t in ("rm_session","event_run_terminal","rm_terminal"):
        try:
            n = c.execute(f"SELECT COUNT(*) FROM {t} WHERE 1=0").fetchone()  # schema touch
        except Exception:
            continue
        try:
            # try common column names
            cols = [r[1] for r in c.execute(f"PRAGMA table_info({t})").fetchall()]
            key = None
            for cand in ("session_id","aggregate_id","sessionID","id"):
                if cand in cols: key = cand; break
            if key:
                cnt = c.execute(f"SELECT COUNT(*) FROM {t} WHERE {key}=?", (sid,)).fetchone()[0]
                out[t] = {"key": key, "count": cnt}
            else:
                out[t] = {"cols": cols, "note": "no session key col"}
        except Exception as e:
            out[t] = {"err": str(e)}
    c.close()
    return out

def main():
    ev = {"session_id": SID, "min_wait_s": MIN_WAIT_S, "started_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    def log(m):
        print(m); ev.setdefault("log", []).append(m)

    # find asked event
    c = db()
    asked = c.execute("SELECT seq,type,data,appended_at_ms FROM event WHERE aggregate_id=? AND type='question.v2.asked' ORDER BY seq ASC LIMIT 1", (SID,)).fetchone()
    c.close()
    if not asked:
        log("FATAL: no asked event"); json.dump(ev, open(OUT,"w",encoding="utf-8"), ensure_ascii=False, indent=2); return
    asked = dict(asked)
    ad = json.loads(asked["data"])
    rid = ad.get("id")
    t_asked_ms = asked["appended_at_ms"]
    asked_seq = asked["seq"]
    ev["asked"] = {"seq": asked_seq, "rid": rid, "appended_at_ms": t_asked_ms,
                   "question": ad.get("questions")}
    log(f"asked seq={asked_seq} rid={rid} t_asked_ms={t_asked_ms}")

    # enforce min wait
    now_ms = int(time.time()*1000)
    elapsed = (now_ms - t_asked_ms)/1000.0
    log(f"elapsed since asked = {elapsed:.1f}s")
    if elapsed < MIN_WAIT_S:
        sleep_s = MIN_WAIT_S - elapsed
        log(f"sleeping {sleep_s:.1f}s to reach total wait >= {MIN_WAIT_S}s")
        time.sleep(sleep_s)
    total_wait = (int(time.time()*1000) - t_asked_ms)/1000.0
    ev["total_wait_s"] = round(total_wait,1)
    log(f"TOTAL WAIT = {total_wait:.1f}s (human did NOT reply during this)")

    # assertions: not killed
    after = events_since(SID, asked_seq)
    types_after = [(e["seq"],e["type"]) for e in after]
    hostile = [e for e in after if e["type"] in ("session.terminal","session.deleted","question.v2.rejected","question.rejected")]
    timeout_rej = [e for e in hostile if e["type"].endswith("rejected")]
    ev["events_after_asked_before_reply"] = [{"seq":e["seq"],"type":e["type"]} for e in after]
    ev["hostile_events"] = [{"seq":e["seq"],"type":e["type"],"data":e["data"][:300]} for e in hostile]
    ev["rm_check"] = rm_rows(SID)
    # kernel health
    hst, hbody = http_get("http://127.0.0.1:23336/healthz")
    try:
        hj = json.loads(hbody); ev["kernel_healthz_before_reply"] = {"status":hst,"pid":hj.get("pid"),"ready":hj.get("ready"),"ok":hj.get("ok")}
    except Exception:
        ev["kernel_healthz_before_reply"] = {"status":hst,"raw":hbody[:200]}
    not_killed = (len(hostile) == 0)
    ev["not_killed_assert"] = not_killed
    log(f"NOT_KILLED = {not_killed}; hostile={ev['hostile_events']}; rm={ev['rm_check']}")

    # reply via bridge
    st, raw = http_post(f"/api/session/{SID}/question/{rid}/reply", {"answers": [["是"]]})
    ev["reply_http"] = st; ev["reply_raw"] = raw[:400]
    log(f"REPLY HTTP {st} :: {raw[:200]}")

    # poll replied
    replied = None
    t0 = time.time()
    while time.time() - t0 < 40:
        after2 = events_since(SID, asked_seq)
        for e in after2:
            if e["type"] == "question.v2.replied":
                dd = json.loads(e["data"])
                if dd.get("id") == rid or rid in e["data"]:
                    replied = {"seq": e["seq"], "data": dd}
                    break
        if replied: break
        time.sleep(1)
    ev["replied"] = replied
    log(f"REPLIED = {json.dumps(replied, ensure_ascii=False)[:400] if replied else 'NONE within 40s'}")

    # final events tail
    ev["events_tail"] = [{"seq":e["seq"],"type":e["type"]} for e in events_since(SID, asked_seq)]

    # verdict-lite
    ev["core_liveness_pass"] = bool(not_killed and st == 200 and replied is not None)
    json.dump(ev, open(OUT,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
    log(f"WROTE {OUT} ; core_liveness_pass={ev['core_liveness_pass']}")

if __name__ == "__main__":
    main()
