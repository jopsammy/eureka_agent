# -*- coding: utf-8 -*-
"""Restart F34-E guard with a longer SSE read timeout (120s) to reduce idle flapping.

Kills only the known guard PID (2380) after verifying it is the f34 guard.
Conservative window stays 15min; root strict 3.
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

ROOT = r"D:\eureka_agent"
MOD = os.path.join(ROOT, "modules")
EV = os.path.join(ROOT, "test_reports", "f34", "f34e")
OUT = os.path.join(ROOT, "test_reports", "f35", "eureka_guard_restart_20261109.out.log")
ERR = os.path.join(ROOT, "test_reports", "f35", "eureka_guard_restart_20261109.err.log")
RESULT = os.path.join(ROOT, "test_reports", "f35", "eureka_guard_restart_20261109.json")
OLD_PID = 2380


def read_json(p):
    try:
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:  # noqa: BLE001
        return {"error": repr(e)}


def session_count():
    try:
        with urllib.request.urlopen("http://127.0.0.1:4096/session", timeout=4) as r:
            d = json.loads(r.read().decode("utf-8", "replace"))
        rows = d if isinstance(d, list) else d.get("sessions", d)
        return len(rows) if hasattr(rows, "__len__") else None
    except Exception as e:  # noqa: BLE001
        return {"error": repr(e)}


def main():
    # verify old pid is the guard before killing
    old_pidfile = read_json(os.path.join(EV, "eureka_guard.pid"))
    if old_pidfile.get("pid") != OLD_PID or old_pidfile.get("kind") != "f34e_eureka_guard_pidfile":
        print(json.dumps({"abort": "pidfile mismatch", "pidfile": old_pidfile}, ensure_ascii=False))
        return
    subprocess.run(["taskkill", "/PID", str(OLD_PID), "/F"], capture_output=True)
    time.sleep(1.5)

    env = os.environ.copy()
    env["PYTHONPATH"] = MOD
    args = [
        sys.executable, "-m", "模块0_核适配层.f34_eureka_guard",
        "--window-ms", "900000",
        "--root-mode", "strict",
        "--root-strict-windows", "3",
        "--scope-directory", ROOT,
        "--eureka-agent", "eureka",
        "--repacing-retry-ms", "5000",
        "--max-root-attempts", "42",
        "--sse-read-timeout", "120",
    ]
    proc = subprocess.Popen(
        args, cwd=ROOT, env=env, creationflags=0x08000000,
        stdout=open(OUT, "ab"), stderr=open(ERR, "ab"),
    )
    pid = proc.pid
    time.sleep(20)
    alive = proc.poll() is None
    hb = read_json(os.path.join(EV, "heartbeat.json"))
    pidfile = read_json(os.path.join(EV, "eureka_guard.pid"))
    events = []
    ep = os.path.join(EV, "events.jsonl")
    if os.path.exists(ep):
        events = open(ep, "r", encoding="utf-8", errors="replace").read().splitlines()[-10:]
    result = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "old_pid": OLD_PID,
        "new_pid": pid,
        "alive_after_20s": alive,
        "sse_read_timeout_s": 120,
        "heartbeat": {k: hb.get(k) for k in ("state", "seq", "windowMs", "rootRepacingSupport", "decision")},
        "stream": hb.get("stream"),
        "pidfile_pid": pidfile.get("pid"),
        "session_count": session_count(),
        "events_tail": events,
    }
    with open(RESULT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
