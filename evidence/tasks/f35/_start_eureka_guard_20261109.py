# -*- coding: utf-8 -*-
"""Start F34-E eureka guard (conservative) + bounded startup observation.

Conservative: window=15min, root strict=3 windows, scope=workspace root,
repacing enabled, max attempts 42. No session is terminated during the short check.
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
OUT = os.path.join(ROOT, "test_reports", "f35", "eureka_guard_start_20261109.out.log")
ERR = os.path.join(ROOT, "test_reports", "f35", "eureka_guard_start_20261109.err.log")
RESULT = os.path.join(ROOT, "test_reports", "f35", "eureka_guard_start_20261109.json")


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
    env = os.environ.copy()
    env["PYTHONPATH"] = MOD
    os.makedirs(EV, exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    pre_sessions = session_count()
    args = [
        sys.executable, "-m", "模块0_核适配层.f34_eureka_guard",
        "--window-ms", "900000",
        "--root-mode", "strict",
        "--root-strict-windows", "3",
        "--scope-directory", ROOT,
        "--eureka-agent", "eureka",
        "--repacing-retry-ms", "5000",
        "--max-root-attempts", "42",
    ]
    proc = subprocess.Popen(
        args, cwd=ROOT, env=env, creationflags=0x08000000,
        stdout=open(OUT, "ab"), stderr=open(ERR, "ab"),
    )
    pid = proc.pid
    time.sleep(12)
    alive = proc.poll() is None
    post_sessions = session_count()
    pidfile = read_json(os.path.join(EV, "eureka_guard.pid"))
    heartbeat = read_json(os.path.join(EV, "heartbeat.json"))
    events_tail = []
    ep = os.path.join(EV, "events.jsonl")
    if os.path.exists(ep):
        try:
            with open(ep, "r", encoding="utf-8", errors="replace") as f:
                events_tail = f.read().splitlines()[-8:]
        except OSError:
            pass
    result = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "guard_pid": pid,
        "alive_after_12s": alive,
        "args": args[2:],
        "pre_session_count": pre_sessions,
        "post_session_count": post_sessions,
        "pidfile": pidfile,
        "heartbeat": heartbeat,
        "events_tail": events_tail,
    }
    with open(RESULT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
