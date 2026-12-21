#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""f42 7L-1: restart 8770 to load 7G-2 ledger-robustness patch + assert endpoints.

Own mechanism only:
  u0_bridge_standalone.status_report -> stop_flow (guard pidfile authority, exact
  single-PID kill, no tree kill, no name matching) -> launch_detached -> poll healthz.

Script discipline (test_reports/f42/_harness/deadline.py):
  inner Deadline(100s) + hard run_with_wall(120s) -> exit 124; every poll loop has an
  iteration cap; finally prints pid/wall; no retry of the same method on failure.
"""
from __future__ import annotations

import json
import os
import socket
import sys
import time
import traceback
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HARNESS = os.path.abspath(os.path.join(HERE, "..", "_harness"))
sys.path.insert(0, HARNESS)
import deadline  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = r"D:\eureka_agent"
MODULE_DIR = os.path.join(ROOT, "modules", "模块0_核适配层")
BASE = "http://127.0.0.1:8770"
KERNEL = "http://127.0.0.1:23336"
TS = time.strftime("%Y%m%d_%H%M%S")
OUT = os.path.join(ROOT, "test_reports", "f42", "wiring", "evidence", "bridge_restart_7l1_" + TS)


def _get(url, timeout=8.0):
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:  # noqa: BLE001
        return None, ("%r" % (e,)).encode("utf-8", "replace")


def _json(body):
    try:
        return json.loads(body.decode("utf-8"))
    except Exception:  # noqa: BLE001
        return None


def _port_open(port, host="127.0.0.1", timeout=0.5):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(timeout)
        return s.connect_ex((host, port)) == 0


def _row(url):
    code, body = _get(url)
    payload = _json(body)
    return {"url": url, "code": code, "payload": payload,
            "head": body[:300].decode("utf-8", "replace")}


def _sessions_count(payload):
    if not isinstance(payload, dict):
        return None
    data = payload.get("data")
    if not isinstance(data, dict):
        return None
    ss = data.get("sessions")
    return len(ss) if isinstance(ss, list) else None


def _kernel_count():
    code, body = _get(KERNEL + "/session")
    payload = _json(body)
    if not isinstance(payload, dict):
        return None
    data = payload.get("data")
    if isinstance(data, list):
        return len(data)
    if isinstance(data, dict) and isinstance(data.get("sessions"), list):
        return len(data["sessions"])
    if isinstance(payload.get("sessions"), list):
        return len(payload["sessions"])
    return None


def main(d: "deadline.Deadline"):
    print("pid=%d" % os.getpid())
    os.makedirs(OUT, exist_ok=True)
    if MODULE_DIR not in sys.path:
        sys.path.insert(0, MODULE_DIR)
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    import u0_bridge_standalone as u0  # noqa: E402

    result = {"startedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "steps": {}}

    # ---------------- pre-state ----------------
    def health_fn():
        code, body = _get(BASE + "/healthz", timeout=4.0)
        return _json(body) if code == 200 else None

    pre_status = u0.status_report(u0.DEFAULT_GUARD_PATH, health_fn=health_fn)
    code_pre, body_pre = _get(BASE + "/healthz", timeout=4.0)
    pre_health = _json(body_pre)
    pre_sessions = _row(BASE + "/api/session")
    result["steps"]["pre"] = {
        "guard_status": pre_status,
        "healthz_code": code_pre,
        "healthz_has_governance": bool(isinstance(pre_health, dict)
                                       and isinstance((pre_health.get("data") or {}).get("governance"), dict)),
        "healthz_pid": (pre_health or {}).get("data", {}).get("pid") if isinstance(pre_health, dict) else None,
        "healthz_uptimeMs": (pre_health or {}).get("data", {}).get("uptimeMs") if isinstance(pre_health, dict) else None,
        "sessions": {"code": pre_sessions["code"], "count": _sessions_count(pre_sessions["payload"])},
        "port_8770_listening": _port_open(8770),
    }
    with open(os.path.join(OUT, "pre_healthz.json"), "w", encoding="utf-8") as fh:
        json.dump(pre_health, fh, ensure_ascii=False, indent=2)
    print("PRE guard=%s bridge_pid=%s port_open=%s governance_key=%s"
          % (json.dumps(pre_status.get("guard"), ensure_ascii=False),
             result["steps"]["pre"]["healthz_pid"],
             result["steps"]["pre"]["port_8770_listening"],
             result["steps"]["pre"]["healthz_has_governance"]))
    d.check()

    # ---------------- stop (own mechanism) ----------------
    t_stop = time.time()
    stop = u0.stop_flow(u0.DEFAULT_GUARD_PATH, wait_dead_fn=u0._wait_dead)
    result["steps"]["stop"] = {
        "at": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t_stop)),
        "detail": stop,
    }
    print("STOP result=%s" % json.dumps(stop, ensure_ascii=False))
    d.check()

    # poll port release <=10s
    released = False
    for _ in range(40):
        d.check()
        if not _port_open(8770):
            released = True
            break
        d.sleep(0.25)
    result["steps"]["stop"]["port_released"] = released
    result["steps"]["stop"]["release_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    print("STOP port_released=%s after_ms=%.0f" % (released, (time.time() - t_stop) * 1000))
    if not released:
        print("RESTART_RESULT=FAIL")
        print("FAIL_REASON=port_8770_not_released_after_10s")
        _write(result)
        sys.exit(2)

    # ---------------- launch (own mechanism) ----------------
    t_launch = time.time()
    launched = u0.launch_detached(port=8770, wait_ready_s=5.0)
    result["steps"]["launch"] = {
        "at": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t_launch)),
        "detail": {k: launched.get(k) for k in
                   ("launched", "reason", "guardPid", "guardPath", "ready", "guardStdout", "guardStderr")},
    }
    print("LAUNCH %s" % json.dumps(result["steps"]["launch"]["detail"], ensure_ascii=False))
    if not launched.get("launched"):
        print("RESTART_RESULT=FAIL")
        print("FAIL_REASON=launch_failed:%s" % launched.get("reason"))
        _write(result)
        sys.exit(2)
    d.check()

    # ---------------- poll healthz <=20s ----------------
    t0 = time.time()
    health = None
    code_post = None
    for _ in range(80):
        d.check()
        if time.time() - t0 > 20.0:
            break
        code_post, body_post = _get(BASE + "/healthz", timeout=3.0)
        if code_post == 200:
            health = _json(body_post)
            break
        d.sleep(0.25)
    up_s = round(time.time() - t_launch, 2)
    result["steps"]["healthz"] = {
        "code": code_post,
        "recovered_after_s": up_s,
        "payload": health,
    }
    with open(os.path.join(OUT, "post_healthz.json"), "w", encoding="utf-8") as fh:
        json.dump(health, fh, ensure_ascii=False, indent=2)
    print("HEALTHZ code=%s recovered_after_s=%.2f" % (code_post, up_s))
    if health is None:
        print("RESTART_RESULT=FAIL")
        print("FAIL_REASON=healthz_not_200_within_20s")
        _write(result)
        sys.exit(2)

    data = health.get("data") if isinstance(health.get("data"), dict) else {}
    gov = data.get("governance") if isinstance(data.get("governance"), dict) else None
    gov_ok = bool(gov) and gov.get("status") == "ok" and gov.get("degraded") is False
    repairs = gov.get("repairs") if gov else None
    print("HEALTHZ pid=%s governance=%s"
          % (data.get("pid"), json.dumps(gov, ensure_ascii=False)[:300] if gov else None))

    # ---------------- endpoints ----------------
    sess = _row(BASE + "/api/session")
    sess_count = _sessions_count(sess["payload"])
    kern_count = _kernel_count()
    active = _row(BASE + "/api/session/active")
    sem = _row(BASE + "/api/capability/semantics")
    result["steps"]["endpoints"] = {
        "session": {"code": sess["code"], "count": sess_count, "kernel_count": kern_count,
                    "list_ok": isinstance((sess["payload"] or {}).get("data", {}).get("sessions"), list)},
        "session_active": {"code": active["code"], "head": active["head"]},
        "capability_semantics": {"code": sem["code"], "head": sem["head"]},
    }
    with open(os.path.join(OUT, "endpoints.json"), "w", encoding="utf-8") as fh:
        json.dump(result["steps"]["endpoints"], fh, ensure_ascii=False, indent=2)
    d.check()

    checks = {
        "healthz_200": code_post == 200,
        "governance_present": gov is not None,
        "governance_status_ok": bool(gov) and gov.get("status") == "ok",
        "governance_not_degraded": bool(gov) and gov.get("degraded") is False,
        "repairs_observed": isinstance(repairs, int),
        "session_200": sess["code"] == 200,
        "session_list_array": isinstance((sess["payload"] or {}).get("data", {}).get("sessions"), list),
        "session_count_nonempty": isinstance(sess_count, int) and sess_count > 0,
        "session_matches_kernel": (sess_count is not None and sess_count == kern_count),
        "session_active_200": active["code"] == 200,
        "capability_semantics_200": sem["code"] == 200,
    }
    hard_keys = [k for k in checks if k != "repairs_observed"]
    ok = all(checks[k] for k in hard_keys)
    result["checks"] = checks
    result["repairs"] = repairs
    result["duration_ms"] = round((time.time() - t_stop) * 1000, 1)
    print("CHECKS=%s" % json.dumps(checks, ensure_ascii=False))
    print("REPAIRS=%s (note: 真账本已于 17:58 手工删除重复行 L4279；新代码 tolerant 加载预期 0 折叠，"
          "修复前副本折叠=1 见 evidence/ledger_robustness/)" % (repairs,))
    print("RESTART_RESULT=%s" % ("PASS" if ok else "FAIL"))
    _write(result)
    if not ok:
        sys.exit(2)


def _write(result):
    os.makedirs(OUT, exist_ok=True)
    result["finishedAt"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    result["evidenceDir"] = OUT
    with open(os.path.join(OUT, "result.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print("EVIDENCE_DIR=%s" % OUT)


if __name__ == "__main__":
    d = deadline.Deadline(100.0, label="bridge-restart-7l1", iterations_cap=2000)
    try:
        deadline.run_with_wall(lambda: main(d), 120.0, hard_exit=True, exit_code=124,
                               label="bridge-restart-7l1-hardwall")
    except SystemExit:
        raise
    except Exception:  # noqa: BLE001
        print("RESTART_RESULT=FAIL")
        traceback.print_exc()
        sys.exit(3)
    finally:
        print("wall_ms=%.1f iterations=%d" % (d.wall_ms(), d.iterations))
