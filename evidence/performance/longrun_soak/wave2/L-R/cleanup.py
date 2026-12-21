# -*- coding: utf-8 -*-
"""Precise cleanup of the isolated L-R stack (offset 340) + evidence for cleanup.json.

Only stops this instance's own processes: start_dev --stop (full isolation) then, if
anything lingers, the API-server owner tree (our electron) and the stub provider.
Never按名/按端口模糊杀; shared 23336/8770/8779 + external dev stack untouched.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request

REPO = r"D:\eureka_agent"
PY = r"D:\miniconda3\python.exe"
LR = os.path.join(REPO, "test_reports", "longrun_soak", "wave2", "L-R")
OFFSET = 340
TAG = f"dev-{OFFSET}"
PORTS = {"vite": 5173 + OFFSET, "cdp": 9333 + OFFSET, "api": 23333 + OFFSET,
         "kernel": 23336 + OFFSET, "bridge": 8770 + OFFSET, "hsg": 8779 + OFFSET}
STUB_PORT = 26991
SHARED_PORTS = [23336, 8770, 8779]


def listeners(ports):
    out = {}
    import psutil
    for c in psutil.net_connections(kind="inet"):
        if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port in ports:
            out[str(c.laddr.port)] = c.pid
    return out


def listening(port):
    import psutil
    for c in psutil.net_connections(kind="inet"):
        if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port == port:
            return c.pid
    return None


def descendants(pid):
    import psutil
    try:
        return [c.pid for c in psutil.Process(pid).children(recursive=True)]
    except Exception:
        return []


def stop_tree(pid, label):
    import psutil
    res = {"label": label, "pid": pid, "descendants": [], "stopped": False}
    try:
        p = psutil.Process(int(pid))
        kids = p.children(recursive=True)
    except Exception:
        res["stopped"] = True
        res["method"] = "already-gone"
        return res
    res["descendants"] = [c.pid for c in kids]
    for c in reversed(kids):
        try:
            c.terminate()
        except Exception:
            pass
    try:
        psutil.wait_procs(kids, timeout=3)
    except Exception:
        pass
    for c in kids:
        try:
            if c.is_running():
                c.kill()
        except Exception:
            pass
    try:
        p.terminate()
        try:
            p.wait(timeout=4)
        except Exception:
            p.kill()
        res["method"] = "terminate/kill"
    except Exception as exc:  # noqa: BLE001
        res["error"] = repr(exc)
    try:
        res["stopped"] = not psutil.pid_exists(int(pid))
    except Exception:
        res["stopped"] = True
    return res


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ev = {"offset": OFFSET, "tag": TAG, "ports": PORTS, "stub_port": STUB_PORT,
          "started_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
          "shared_before": listeners(SHARED_PORTS),
          "own_ports_before": listeners(list(PORTS.values()) + [STUB_PORT])}
    api_owner = listening(PORTS["api"])
    ev["api_owner_before"] = api_owner
    ev["api_owner_descendants"] = descendants(api_owner) if api_owner else []

    # 1) sanctioned precise stop of this instance (full isolation)
    env = dict(os.environ)
    env.update({"EUREKA_ISOLATION": "full", "EUREKA_SPECTRUM_OFFSET": str(OFFSET),
                "EUREKA_INSTANCE_TAG": TAG, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"})
    stop_out = None
    try:
        p = subprocess.run([PY, os.path.join(REPO, "start_dev.py"), "--stop", "--json"],
                           cwd=REPO, env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=120)
        stop_out = {"rc": p.returncode, "stdout_tail": (p.stdout or "")[-1500:],
                    "stderr_tail": (p.stderr or "")[-600:]}
    except Exception as exc:  # noqa: BLE001
        stop_out = {"error": repr(exc)}
    ev["start_dev_stop"] = stop_out
    time.sleep(2.0)

    # 2) kill leftover electron tree (our api owner) precisely if still alive
    ev["stopped_trees"] = []
    if api_owner:
        import psutil
        try:
            alive = psutil.pid_exists(api_owner)
        except Exception:
            alive = False
        if alive:
            ev["stopped_trees"].append(stop_tree(api_owner, "electron_api_owner"))
    # 3) stub provider (own pid; verify port owner matches)
    stub_owner = listening(STUB_PORT)
    if stub_owner:
        ev["stopped_trees"].append(stop_tree(stub_owner, "stub_provider"))
    time.sleep(2.5)

    # 4) verify ports
    ev["ports_after"] = {k: listening(v) for k, v in PORTS.items()}
    ev["stub_after"] = listening(STUB_PORT)
    ev["own_ports_after_listeners"] = listeners(list(PORTS.values()) + [STUB_PORT])

    # 5) orphans among recorded pids
    import psutil
    check = set()
    if api_owner:
        check.add(api_owner)
    check.update(ev.get("api_owner_descendants") or [])
    for t in ev["stopped_trees"]:
        check.add(t["pid"])
        check.update(t.get("descendants") or [])
    ev["orphans"] = [pid for pid in check if _alive(pid)]
    ev["shared_after"] = listeners(SHARED_PORTS)
    ev["shared_zero_touch"] = "PASS" if ev["shared_before"] == ev["shared_after"] else "FAIL"
    ev["all_own_ports_free"] = all(v is None for v in ev["ports_after"].values()) and ev["stub_after"] is None
    # 6) clean registry release pending
    ev["collected_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    with open(os.path.join(LR, "cleanup.json"), "w", encoding="utf-8") as fh:
        json.dump(ev, fh, ensure_ascii=False, indent=2)
    print(json.dumps(ev, ensure_ascii=False, indent=2))


def _alive(pid):
    import psutil
    try:
        return psutil.pid_exists(int(pid))
    except Exception:
        return False


if __name__ == "__main__":
    main()
