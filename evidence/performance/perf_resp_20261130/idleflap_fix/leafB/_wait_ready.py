#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bounded poll for new kernel ready after restart. Deadline <=90s (code-level)."""
import sys, json, time, urllib.request

PORT = 23336
EVENTS = r"D:\eureka_agent\test_reports\kernel_guardian_events.log"
OUT = sys.argv[1] if len(sys.argv) > 1 else r"D:\eureka_agent\test_reports\perf_resp_20261130\idleflap_fix\leafB\restart_wait.json"
DEADLINE_S = 90


def avail_mb():
    import psutil
    return int(psutil.virtual_memory().available / 1024 / 1024)


def hz():
    try:
        raw = urllib.request.urlopen("http://127.0.0.1:%d/healthz" % PORT, timeout=2.5).read().decode("utf-8")
        d = json.loads(raw); c = d.get("counters") or {}
        return {"ok": d.get("ok"), "ready": d.get("ready"), "pid": d.get("pid"),
                "lag": c.get("event_append_lag_ms"), "depth": c.get("queue_depth"),
                "since_start": c.get("events_appended_since_start")}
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
                    out.append(line.strip())
    except Exception:
        pass
    return out


def main():
    t0 = time.time(); start = nlines(); attempts = []; ready = False
    deadline = t0 + DEADLINE_S
    while time.time() < deadline:
        h = hz(); a = avail_mb(); el = round(time.time() - t0, 1)
        ok_ready = bool(h.get("ok") and h.get("ready"))
        attempts.append({"t_s": el, "avail_mb": a, "hz": h, "ready": ok_ready})
        if ok_ready:
            ready = True
            break
        time.sleep(3)
    new_events = tail_since(start)
    kinds = {}
    for ln in new_events:
        try:
            ev = json.loads(ln).get("event")
            kinds[ev] = kinds.get(ev, 0) + 1
        except Exception:
            pass
    res = {"deadline_s": DEADLINE_S, "elapsed_s": round(time.time() - t0, 1),
           "ready": ready, "attempts": attempts, "new_event_kinds": kinds,
           "new_events": new_events, "n_attempts": len(attempts)}
    json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("ready=%s elapsed=%.1fs attempts=%d kinds=%s" % (ready, time.time() - t0, len(attempts), kinds))
    if ready:
        last = attempts[-1]
        print("kernel_pid=%s avail=%s lag=%s depth=%s since_start=%s" % (
            last["hz"].get("pid"), last["avail_mb"], last["hz"].get("lag"),
            last["hz"].get("depth"), last["hz"].get("since_start")))
    else:
        print("NOT_READY; last=", json.dumps(attempts[-1] if attempts else {}, ensure_ascii=False))


if __name__ == "__main__":
    main()
