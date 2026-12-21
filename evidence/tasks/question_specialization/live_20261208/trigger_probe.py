import json, time, sqlite3, urllib.request, urllib.error, sys, os, io

BRIDGE = "http://127.0.0.1:8770"
DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
OUT = r"C:\Users\jopsa\AppData\Local\Temp\opencode\qtest\trigger_out.json"

PROMPT = ("这是一次内核 question 工具能力的验收测试。请立即调用 `question` 工具向你的人类用户提出一个简单的"
          "是非问题，问题文本用「是否继续？」，提供的选项只包含「是」和「否」两个。"
          "你必须真的发起一次 question 工具调用（不要只回复文字说明，也不要调用其它工具）。调用后停下等待回答。")

def http_post(path, body, timeout=30):
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(BRIDGE + path, data=data, method="POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
            return r.status, raw
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return None, f"{type(e).__name__}: {e}"

def db_conn():
    c = sqlite3.connect(DB, timeout=10)
    c.row_factory = sqlite3.Row
    return c

def get_events(sid, since_seq=-1):
    c = db_conn()
    rows = c.execute(
        "SELECT seq,type,data,appended_at_ms FROM event WHERE aggregate_id=? AND seq>? ORDER BY seq",
        (sid, since_seq)).fetchall()
    c.close()
    return [dict(r) for r in rows]

def main():
    log = {"steps": []}
    def L(msg):
        print(msg)
        log["steps"].append(msg)

    # create session
    st, raw = http_post("/api/session", {"agent": "eureka"})
    L(f"create_session HTTP {st}: {raw[:300]}")
    log["create_http"] = st; log["create_raw"] = raw
    sid = None
    try:
        j = json.loads(raw)
        def dig(o):
            if isinstance(o, dict):
                if isinstance(o.get("id"), str) and o["id"].startswith("ses_"):
                    return o["id"]
                for v in o.values():
                    r = dig(v)
                    if r: return r
            return None
        sid = dig(j)
    except Exception as e:
        L(f"parse create err: {e}")
    L(f"SESSION_ID={sid}")
    log["session_id"] = sid
    if not sid:
        json.dump(log, open(OUT,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
        return

    # baseline seq
    ev0 = get_events(sid, -1)
    base_seq = ev0[-1]["seq"] if ev0 else -1
    L(f"baseline last seq = {base_seq}")

    # send prompt
    st2, raw2 = http_post(f"/api/session/{sid}/prompt", {"prompt": {"text": PROMPT}})
    L(f"send_prompt HTTP {st2}: {raw2[:300]}")
    log["prompt_http"] = st2; log["prompt_raw"] = raw2

    # poll for question.v2.asked
    asked = None
    t0 = time.time()
    seen_types = set()
    while time.time() - t0 < 110:
        evs = get_events(sid, base_seq)
        for e in evs:
            seen_types.add(e["type"])
            if e["type"] in ("question.v2.asked", "question.asked"):
                asked = e
                break
        if asked:
            break
        time.sleep(2)
    L(f"seen event types during wait ({int(time.time()-t0)}s): {sorted(seen_types)}")
    log["seen_types"] = sorted(seen_types)
    if asked:
        d = json.loads(asked["data"])
        L(f"***** ASKED FOUND: seq={asked['seq']} type={asked['type']} data={json.dumps(d, ensure_ascii=False)[:400]}")
        log["asked"] = asked
    else:
        L("***** NO question.v2.asked within 110s")
        # dump last events for that session
        evs = get_events(sid, base_seq)
        log["tail_events"] = [{"seq":e["seq"],"type":e["type"],"data":e["data"][:200]} for e in evs[-15:]]
        for e in evs[-15:]:
            L(f"  seq={e['seq']} {e['type']} :: {e['data'][:160]}")

    json.dump(log, open(OUT,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
    L(f"WROTE {OUT}")

if __name__ == "__main__":
    main()
