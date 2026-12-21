import sys, os, json, math, statistics
sys.stdout.reconfigure(encoding="utf-8")
OUT = os.path.dirname(os.path.abspath(__file__))
EVID = os.path.join(OUT, "evidence.json")
LOGDIR = os.path.join(os.environ.get("APPDATA", ""), "EurekaAgentDev", "logs")


def pct(vals, q):
    vals = [x for x in vals if x is not None]
    if not vals:
        return None
    v = sorted(vals)
    if len(v) == 1:
        return v[0]
    k = (len(v) - 1) * q
    f = math.floor(k); c = math.ceil(k)
    if f == c:
        return round(v[int(k)], 1)
    return round(v[f] + (v[c] - v[f]) * (k - f), 1)


def summarize(vals):
    vals = [x for x in vals if x is not None]
    return {"n": len(vals), "p50": pct(vals, .5), "p95": pct(vals, .95),
            "min": round(min(vals), 1) if vals else None,
            "max": round(max(vals), 1) if vals else None,
            "mean": round(sum(vals) / len(vals), 1) if vals else None}


def main():
    ev = json.load(open(EVID, encoding="utf-8"))
    # ---- log records ----
    recs = []
    try:
        files = [os.path.join(LOGDIR, n) for n in os.listdir(LOGDIR)
                 if n.startswith("app.2026-12-01") and n.endswith(".log")]
        for p in files:
            for line in open(p, encoding="utf-8", errors="replace"):
                line = line.strip()
                if not line:
                    continue
                try:
                    o = json.loads(line)
                except Exception:
                    continue
                if o.get("message") in ("Eureka invoke perf trace", "Eureka kernel session created", "Eureka prompt submitted"):
                    recs.append(o)
    except Exception as e:
        ev["segments_error"] = str(e)[:200]
    traces = [r for r in recs if r.get("message") == "Eureka invoke perf trace"]
    created = [r for r in recs if r.get("message") == "Eureka kernel session created"]

    def cherry_of(sid):
        return (sid or "").replace("session-item-", "")

    def seg_for_cherry(cid):
        ts = [r for r in traces if r.get("cherrySessionId") == cid]
        ks = [r for r in created if r.get("cherrySessionId") == cid]
        return {
            "cherrySessionId": cid,
            "trace_count": len(ts),
            "beforeHookMs": [r.get("beforeHookMs") for r in ts],
            "sendPromptMs": [r.get("sendPromptMs") for r in ts],
            "trace_ts": [r.get("timestamp") for r in ts],
            "kernelSessionIds": sorted(set(r.get("kernelSessionId") for r in ks)),
        }

    # ---- cold ----
    cold_ok = [t for t in ev["cold"] if t.get("first_assistant_visible_ms") is not None]
    for t in ev["cold"]:
        sid = t.get("new_session", {}).get("sid_after")
        t["segments_post"] = seg_for_cherry(cherry_of(sid))
    # warmup segment (known from phase/log): pick the trace just before cold_0 timestamps is hard; store separately
    # ---- warm ----
    warm = ev.get("warm", [])
    coldfirst = [t for t in warm if t.get("_is_cold_first")]
    warm_ok = [t for t in warm if t.get("success") and not t.get("_is_cold_first")
               and t.get("first_assistant_visible_ms") is not None]
    warm_fail = [t for t in warm if not t.get("success")]
    warm_sid = None
    try:
        st = json.load(open(os.path.join(OUT, "_state.json"), encoding="utf-8"))
        warm_sid = st.get("warm_session", {}).get("sid")
    except Exception:
        pass
    warm_cid = cherry_of(warm_sid)
    warm_seg = seg_for_cherry(warm_cid)
    if coldfirst:
        coldfirst[0]["segments_post"] = seg_for_cherry(cherry_of(coldfirst[0].get("new_session", {}).get("sid_after")))

    cold_first = [t["first_assistant_visible_ms"] for t in cold_ok]
    cold_echo = [t["local_echo_render_ms"] for t in cold_ok]
    warm_first = [t["first_assistant_visible_ms"] for t in warm_ok]
    warm_echo = [t["local_echo_render_ms"] for t in warm_ok]

    ev["segments_all"] = {
        "F02R9B_available": False,
        "F02R9B_note": "no F02R9B lines present in app.2026-12-01*.log during run",
        "warm_session": warm_seg,
        "cold_sessions": [t["segments_post"] for t in ev["cold"]],
        "warm_cold_first": coldfirst[0]["segments_post"] if coldfirst else None,
        "kernel_session_created_total": len(created),
    }

    def seg_flat(seg):
        return seg.get("beforeHookMs", []), seg.get("sendPromptMs", [])

    all_bh = []
    all_sp = []
    for t in ev["cold"]:
        b, s = seg_flat(t["segments_post"]); all_bh += b; all_sp += s
    b, s = seg_flat(warm_seg); all_bh += b; all_sp += s

    ev["summary"] = {
        "cold": {
            "n": len(cold_ok),
            "attempted": len(ev["cold"]),
            "first_assistant_visible_ms": summarize(cold_first),
            "local_echo_ms_median": pct(cold_echo, .5),
            "incremental_all": all(bool(t.get("incremental")) for t in cold_ok),
        },
        "warm": {
            "n_success": len(warm_ok),
            "attempts": len(warm),
            "failed_attempts": len(warm_fail),
            "first_assistant_visible_ms": summarize(warm_first),
            "local_echo_ms_median": pct(warm_echo, .5),
            "incremental_count": sum(1 for t in warm_ok if t.get("incremental")),
            "incremental_all": all(bool(t.get("incremental")) for t in warm_ok),
            "fail_breakdown": {
                "submitted_no_assistant_events": sum(1 for t in warm_fail if t.get("empty_response")),
                "no_prompt_submitted_trace": sum(1 for t in warm_fail if t.get("fail_reason") == "no_prompt_submitted_trace"),
            },
        },
        "segments": {
            "beforeHookMs": summarize(all_bh),
            "sendPromptMs": summarize(all_sp),
            "F02R9B_available": False,
        },
    }
    ev["meta"]["postprocessed_at"] = __import__("datetime").datetime.now().isoformat(timespec="seconds")
    json.dump(ev, open(EVID, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(ev["summary"], ensure_ascii=False, indent=1))
    print("warm_cid", warm_cid, "trace_count", warm_seg["trace_count"])
    print("cold segs", [(t['tag'], t['segments_post']['beforeHookMs'], t['segments_post']['sendPromptMs']) for t in ev['cold']])


if __name__ == "__main__":
    main()
