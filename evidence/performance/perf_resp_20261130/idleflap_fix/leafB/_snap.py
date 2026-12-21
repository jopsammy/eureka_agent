#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deploy-leaf B snapshot probe (read-only). Usage: python _snap.py OUT.json [label]"""
import sys, json, os, time, urllib.request

PORT = 23336
GUARD = r"D:\eureka_agent\test_reports\kernel_standalone_guard.json"
EVENTS = r"D:\eureka_agent\test_reports\kernel_guardian_events.log"


def avail_mb():
    import psutil
    return int(psutil.virtual_memory().available / 1024 / 1024)


def owner_pid(port):
    try:
        import psutil
        for c in psutil.net_connections(kind="inet"):
            try:
                if c.laddr and c.laddr.port == port and c.status == psutil.CONN_LISTEN and c.pid:
                    return c.pid
            except Exception:
                pass
    except Exception:
        pass
    return None


def proc_info(pid):
    if not pid:
        return None
    try:
        import psutil, datetime
        p = psutil.Process(pid)
        return {
            "pid": pid,
            "name": p.name(),
            "ppid": p.ppid(),
            "start_time": datetime.datetime.fromtimestamp(p.create_time()).isoformat(),
            "start_ts": p.create_time(),
            "rss_mb": int(p.memory_info().rss / 1024 / 1024),
        }
    except Exception as e:
        return {"pid": pid, "error": repr(e)}


def healthz():
    try:
        raw = urllib.request.urlopen("http://127.0.0.1:%d/healthz" % PORT, timeout=3).read().decode("utf-8")
        d = json.loads(raw)
        c = d.get("counters") or {}
        return {
            "ok": d.get("ok"), "ready": d.get("ready"), "pid": d.get("pid"),
            "uptime_ms": d.get("uptime_ms"), "now_ms": d.get("now_ms"),
            "counters": {
                "event_append_lag_ms": c.get("event_append_lag_ms"),
                "queue_depth": c.get("queue_depth"),
                "queue_depth_max": c.get("queue_depth_max"),
                "events_appended_since_start": c.get("events_appended_since_start"),
                "events_appended_total": c.get("events_appended_total"),
            },
            "pool": {"n_current": (d.get("pool") or {}).get("n_current"),
                     "shards": (d.get("pool") or {}).get("shards")},
        }
    except Exception as e:
        return {"error": repr(e)}


def main():
    out = sys.argv[1]
    label = sys.argv[2] if len(sys.argv) > 2 else ""
    guard = None
    try:
        guard = json.load(open(GUARD, encoding="utf-8"))
    except Exception as e:
        guard = {"error": repr(e)}
    opid = owner_pid(PORT)
    try:
        nlines = sum(1 for _ in open(EVENTS, encoding="utf-8", errors="replace"))
    except Exception:
        nlines = None
    snap = {
        "label": label,
        "ts_iso": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "ts_epoch": time.time(),
        "avail_mb": avail_mb(),
        "port": PORT,
        "port_owner_pid": opid,
        "guard_record": guard,
        "guard_pid": (guard or {}).get("pid"),
        "guard_state": (guard or {}).get("state"),
        "guard_canonicalPort": (guard or {}).get("canonicalPort"),
        "guard_startedAtMs": (guard or {}).get("startedAtMs"),
        "owner_proc": proc_info(opid),
        "guard_proc": proc_info((guard or {}).get("pid")),
        "healthz": healthz(),
        "events_log_lines": nlines,
        "gate_MB": 6144,
        "gate_ok": avail_mb() >= 6144,
    }
    json.dump(snap, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(json.dumps({k: snap[k] for k in ("label","ts_iso","avail_mb","gate_ok","port_owner_pid",
                                           "guard_pid","guard_state","events_log_lines")}, ensure_ascii=False))
    hz = snap["healthz"]
    print("healthz:", json.dumps(hz.get("counters") if isinstance(hz, dict) else hz, ensure_ascii=False))


if __name__ == "__main__":
    main()
