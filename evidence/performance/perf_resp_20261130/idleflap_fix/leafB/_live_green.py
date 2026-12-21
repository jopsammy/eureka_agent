#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Live GREEN: trigger one append -> idle 60s -> assert no idle-flap respawn. Deadline <=120s."""
import sys, json, time, urllib.request

PORT = 23336
EVENTS = r"D:\eureka_agent\test_reports\kernel_guardian_events.log"
OUT = sys.argv[1] if len(sys.argv) > 1 else r"D:\eureka_agent\test_reports\perf_resp_20261130\idleflap_fix\leafB\live_green_idle60.json"
IDLE_S = 60


def avail_mb():
    import psutil
    return int(psutil.virtual_memory().available / 1024 / 1024)


def hz():
    try:
        raw = urllib.request.urlopen("http://127.0.0.1:%d/healthz" % PORT, timeout=2.5).read().decode("utf-8")
        d = json.loads(raw); c = d.get("counters") or {}
        return {"ok": d.get("ok"), "ready": d.get("ready"), "pid": d.get("pid"),
                "lag": c.get("event_append_lag_ms"), "depth": c.get("queue_depth"),
                "since_start": c.get("events_appended_since_start"),
                "total": c.get("events_appended_total")}
    except Exception as e:
        return {"err": type(e).__name__}


def nlines():
    try:
        return sum(1 for _ in open(EVENTS, encoding="utf-8", errors="replace"))
    except Exception:
        return -1


def tail_since(start):
    out = []
    try:
        with open(EVENTS, encoding="utf-8", errors="replace") as f:
            for i, line in enumerate(f):
                if i >= start:
                    try:
                        out.append(json.loads(line.strip()))
                    except Exception:
                        pass
    except Exception:
        pass
    return out


def post_session():
    body = json.dumps({"agent": "eureka",
                       "model": {"provider": "Cherry-deepseek", "model_id": "deepseek-v4-flash"},
                       "metadata": {"title": "idleflap-green-smoke"}}).encode("utf-8")
    req = urllib.request.Request("http://127.0.0.1:%d/session" % PORT, data=body,
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        r = urllib.request.urlopen(req, timeout=10)
        return r.status, r.read().decode("utf-8")[:400]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8")[:400]
    except Exception as e:
        return None, repr(e)


def main():
    t_start = time.time()
    start_line = nlines()
    h0 = hz()
    pid_before = h0.get("pid")
    pstatus, pbody = post_session()
    print("POST /session ->", pstatus, pbody[:220])

    # poll until lag non-null & since_start>=1
    trig_line = None; h = None; ok_append = False
    t0 = time.time()
    while time.time() - t0 < 20:
        h = hz()
        if isinstance(h.get("lag"), (int, float)) and (h.get("since_start") or 0) >= 1:
            ok_append = True; trig_line = nlines(); break
        time.sleep(1.5)

    if not ok_append:
        res = {"verdict": "BLOCKED", "reason": "no_append_observed_lag_still_null",
               "post_status": pstatus, "post_body": pbody, "hz_after_post": h,
               "pid_before": pid_before, "elapsed_s": round(time.time() - t_start, 1)}
        json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("BLOCKED:", json.dumps(res, ensure_ascii=False))
        return

    base = {"t_s": 0.0, "avail_mb": avail_mb(), "lag": h.get("lag"), "depth": h.get("depth"),
            "since_start": h.get("since_start"), "pid": h.get("pid"), "evt_line": trig_line}
    series = [base]
    t1 = time.time(); pid0 = h.get("pid")
    while time.time() - t1 < IDLE_S:
        time.sleep(10)
        h = hz()
        series.append({"t_s": round(time.time() - t1, 1), "avail_mb": avail_mb(),
                       "lag": h.get("lag"), "depth": h.get("depth"),
                       "since_start": h.get("since_start"), "pid": h.get("pid"),
                       "evt_line": nlines()})

    new_evts = tail_since(trig_line)
    flap_kinds = ("half_dead", "respawn", "spawn_gate_denied", "respawn_fail", "probe_miss")
    flap = [e for e in new_evts if e.get("event") in flap_kinds]
    lags = [s["lag"] for s in series if isinstance(s["lag"], (int, float))]
    maxlag = max(lags) if lags else None
    pid_stable = all(s.get("pid") == pid0 for s in series)
    reached_30s = (maxlag is not None and maxlag > 30000)
    depths = [s["depth"] for s in series]
    if flap or not pid_stable:
        verdict = "FAIL"
    elif reached_30s:
        verdict = "PASS"
    else:
        verdict = "UNDECIDABLE_lag_never_exceeded_30s"
    res = {
        "verdict": verdict, "post_status": pstatus,
        "pid_before": pid_before, "pid_during": pid0, "pid_stable": pid_stable,
        "reached_lag_gt_30000ms": reached_30s, "max_lag_ms": maxlag,
        "depths_seen": depths, "idle_window_s": IDLE_S,
        "trig_line": trig_line, "baseline": base, "series": series,
        "flap_events_in_window": flap, "new_event_kinds": {},
        "elapsed_s": round(time.time() - t_start, 1),
    }
    for e in new_evts:
        k = e.get("event"); res["new_event_kinds"][k] = res["new_event_kinds"].get(k, 0) + 1
    json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("VERDICT=", verdict, "max_lag=", maxlag, "pid_stable=", pid_stable,
          "flap=", [e.get("event") for e in flap], "depth_seen=", set(depths),
          "new_kinds=", res["new_event_kinds"], "elapsed=", res["elapsed_s"])
    print("lag_series=", [s["lag"] for s in series])


if __name__ == "__main__":
    main()
