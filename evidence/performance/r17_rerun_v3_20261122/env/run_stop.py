# -*- coding: utf-8 -*-
"""Controlled stop of the R17-RERUN-V3 dev-70 stack (recorded PID trees only).

Allowed to stop ONLY:
  * start_dev.py --stop --json (its own recorded child + dev tree + instance ports)
  * recorded bridge guard 33368 (tree -> bridge 38656) and kernel 31692
No name/port-wide kill. Any survivor whose owner is not in the recorded set is
reported as foreign and left alone (that would be a BLOCKED precondition).

Writes env/11_stop.json (+ raw console capture env/11a_stop_dev_raw.txt).
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import time

import psutil

ROOT = pathlib.Path(r"D:\eureka_agent")
ENV = ROOT / "test_reports" / "r17_rerun_v3_20261122" / "env"
OUT = ENV / "11_stop.json"
RAW = ENV / "11a_stop_dev_raw.txt"
DEV_PORTS = (5243, 9403, 23403, 23404, 8781, 23342)
RECORDED = [40784, 22180, 31692, 38656, 33368]
SHARED = (23336, 8770, 8779, 23333)
PROTECTED = (8788, 23349, 9410, 5250, 5232, 9392, 23392, 23407)


def listen_map():
    out = {}
    for c in psutil.net_connections(kind="inet"):
        if c.status == psutil.CONN_LISTEN and c.laddr and c.pid:
            out.setdefault(int(c.laddr.port), set()).add(int(c.pid))
    return {k: sorted(v) for k, v in out.items()}


def alive(pid):
    try:
        return psutil.Process(int(pid)).is_running()
    except Exception:  # noqa: BLE001
        return False


def taskkill(pid, label):
    p = subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                       capture_output=True)
    out = (p.stdout or b"") + (p.stderr or b"")
    try:
        txt = out.decode("cp936", "replace")
    except Exception:  # noqa: BLE001
        txt = out.decode("utf-8", "replace")
    return {"pid": pid, "label": label, "argv": ["taskkill", "/PID", str(pid), "/T", "/F"],
            "rc": p.returncode, "output": txt.strip()[:400]}


def main():
    lm_before = listen_map()
    before = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "recorded_pids": {str(p): {"alive": alive(p)} for p in RECORDED},
        "port_owners": {str(p): lm_before.get(p, []) for p in DEV_PORTS},
        "shared_owners": {str(p): lm_before.get(p, []) for p in SHARED},
        "protected_owners": {str(p): lm_before.get(p, []) for p in PROTECTED},
        "avail_mb": int(psutil.virtual_memory().available / (1024 * 1024)),
    }

    env = dict(os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = "70"
    env["EUREKA_INSTANCE_TAG"] = "dev-70"
    env["PYTHONIOENCODING"] = "utf-8"
    p = subprocess.run([sys.executable, str(ROOT / "start_dev.py"), "--stop", "--json"],
                       cwd=str(ROOT), env=env, capture_output=True, timeout=180)
    stdout = (p.stdout or b"").decode("utf-8", "replace")
    stderr = (p.stderr or b"").decode("utf-8", "replace")
    RAW.write_text("rc=%d\n---stdout---\n%s\n---stderr---\n%s\n" % (p.returncode, stdout, stderr),
                   encoding="utf-8")
    stop_doc = None
    try:
        stop_doc = json.loads(stdout) if stdout.strip().startswith("{") else None
    except Exception:  # noqa: BLE001
        stop_doc = None

    lm = listen_map()
    kills = []
    foreign = []
    # bridge first (guard tree), then kernel - so no guardian can respawn the bridge
    for port, label in ((8781, "bridge"), (23342, "kernel")):
        owners = lm.get(port, [])
        for owner in owners:
            if owner not in RECORDED:
                foreign.append({"port": port, "owner": owner,
                                "reason": "owner_not_in_recorded_set - NOT killed"})
        guard = 33368 if label == "bridge" else None
        if guard and alive(guard):
            kills.append(taskkill(guard, "bridge_guard_8781"))
        elif owners:
            for owner in owners:
                if owner in RECORDED and alive(owner):
                    kills.append(taskkill(owner, "%s_owner_%d" % (label, port)))
    # any recorded PID still alive (e.g. start_dev 40784 if --stop missed it)
    for pid in RECORDED:
        if alive(pid) and pid not in [k["pid"] for k in kills]:
            kills.append(taskkill(pid, "recorded_pid_leftover"))
    time.sleep(2.0)

    lm_after = listen_map()
    payload = {
        "step": "controlled stop (start_dev --stop + recorded-PID residuals)",
        "before": before,
        "start_dev_stop": {
            "raw_capture": str(RAW),
            "rc": p.returncode,
            "stdout_parse": "json" if stop_doc else "unparsed_console",
            "json": stop_doc,
        },
        "kills": kills,
        "foreign_untouched": foreign,
        "after": {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "port_owners": {str(x): lm_after.get(x, []) for x in DEV_PORTS},
            "ports_free": {str(x): len(lm_after.get(x, [])) == 0 for x in DEV_PORTS},
            "recorded_pids_alive": {str(x): alive(x) for x in RECORDED},
            "shared_owners": {str(x): lm_after.get(x, []) for x in SHARED},
            "protected_owners": {str(x): lm_after.get(x, []) for x in PROTECTED},
            "avail_mb": int(psutil.virtual_memory().available / (1024 * 1024)),
        },
        "shared_unchanged": {str(x): before["shared_owners"][str(x)] == lm_after.get(x, [])
                             for x in SHARED},
        "protected_unchanged": {str(x): before["protected_owners"][str(x)] == lm_after.get(x, [])
                                for x in PROTECTED},
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "out": str(OUT),
        "stop_rc": p.returncode,
        "kills": [k["pid"] for k in kills],
        "ports_free": payload["after"]["ports_free"],
        "recorded_alive": [k for k, v in payload["after"]["recorded_pids_alive"].items() if v],
        "foreign_untouched": foreign,
        "shared_unchanged": all(payload["shared_unchanged"].values()),
        "protected_unchanged": all(payload["protected_unchanged"].values()),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
