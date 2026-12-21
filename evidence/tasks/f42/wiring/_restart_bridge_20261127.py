#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""f42 7G-1 restart 8770 via u0_bridge_standalone own mechanism + endpoint verify.

Uses module-owned launch_detached (guard pidfile / sidecar / lock). Time wall:
Deadline(110s) + hard watchdog -> exit 124.
"""
from __future__ import annotations

import json
import os
import sys
import time
import traceback
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HARNESS = os.path.abspath(os.path.join(HERE, "..", "_harness"))
sys.path.insert(0, HARNESS)
import deadline  # noqa: E402

ROOT = r"D:\eureka_agent"
MODULE_DIR = os.path.join(ROOT, "modules", "模块0_核适配层")
BASE = "http://127.0.0.1:8770"


def get(url, timeout=5.0):
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            return r.status, body
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:  # noqa: BLE001
        return None, ("%r" % e).encode("utf-8", "replace")


def parse(body):
    try:
        return json.loads(body.decode("utf-8"))
    except Exception:
        return None


def main(d: "deadline.Deadline"):
    print("pid=%d" % os.getpid())
    if MODULE_DIR not in sys.path:
        sys.path.insert(0, MODULE_DIR)
    sys.path.insert(0, ROOT)
    import u0_bridge_standalone as u0  # noqa: E402

    status = u0.status_report(u0.DEFAULT_GUARD_PATH)
    print("pre_status=%s" % json.dumps(status, ensure_ascii=False))
    d.check()

    launched = u0.launch_detached(port=8770, wait_ready_s=5.0)
    print("launch=%s" % json.dumps(
        {k: launched.get(k) for k in ("launched", "reason", "guardPid", "guardPath", "ready")},
        ensure_ascii=False))
    if not launched.get("launched") and launched.get("reason") != "already_running":
        print("RESTART_RESULT=FAIL")
        print("FAIL_REASON=launch_failed:%s" % launched.get("reason"))
        sys.exit(2)
    guard_pid = launched.get("guardPid")
    d.check()

    # ---- poll /healthz <= 20s -------------------------------------------
    t0 = time.time()
    health = None
    while time.time() - t0 < 20.0:
        d.check()
        code, body = get(BASE + "/healthz", timeout=3.0)
        if code == 200:
            health = parse(body)
            break
        d.sleep(0.5)
    print("healthz_code=%s up_s=%.1f" % (code if health is not None else None,
                                         time.time() - t0))
    if health is None:
        print("RESTART_RESULT=FAIL")
        print("FAIL_REASON=healthz_not_200_within_20s")
        sys.exit(2)
    print("healthz=%s" % json.dumps(
        {k: health.get(k) for k in ("ok", "status", "bridgePid", "kernelBaseUrl") if k in health},
        ensure_ascii=False)[:400])

    # ---- endpoint checks -------------------------------------------------
    results = {}
    code, body = get(BASE + "/api/session", timeout=10.0)
    sess = parse(body)
    ok_sessions = (code == 200 and isinstance(sess, dict)
                   and isinstance((sess.get("data") or {}).get("sessions"), list))
    results["GET /api/session"] = {"code": code, "sessions_is_list": ok_sessions,
                                   "count": len((sess or {}).get("data", {}).get("sessions", []))
                                   if isinstance(sess, dict) else None}
    d.check()

    code, body = get(BASE + "/api/session/active", timeout=10.0)
    results["GET /api/session/active"] = {"code": code, "body_head": body[:200].decode("utf-8", "replace")}
    ok_active = (code == 200)
    d.check()

    code, body = get(BASE + "/api/capability/semantics", timeout=10.0)
    results["GET /api/capability/semantics"] = {"code": code, "body_head": body[:200].decode("utf-8", "replace")}
    ok_sem = (code == 200)
    d.check()

    print("endpoints=%s" % json.dumps(results, ensure_ascii=False))
    all_ok = ok_sessions and ok_active and ok_sem
    print("RESTART_RESULT=%s" % ("PASS" if all_ok else "FAIL"))
    if not all_ok:
        sys.exit(2)
    print("RECOVERY_EPOCH=%s" % time.strftime("%Y-%m-%dT%H:%M:%S"))
    print("guardPid=%s" % guard_pid)
    print("SUMMARY=%s" % json.dumps(d.summary(), ensure_ascii=False))


if __name__ == "__main__":
    d = deadline.Deadline(110.0, label="bridge-restart", iterations_cap=5000)
    try:
        deadline.run_with_wall(lambda: main(d), 120.0, hard_exit=True, exit_code=124,
                               label="bridge-restart-hardwall")
    except SystemExit:
        raise
    except Exception:
        print("RESTART_RESULT=FAIL")
        traceback.print_exc()
        sys.exit(3)
    finally:
        print("wall_ms=%.1f iterations=%d" % (d.wall_ms(), d.iterations))
