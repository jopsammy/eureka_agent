# -*- coding: utf-8 -*-
"""Collect read-only evidence for verify2 (live stack, guard, mis-kill)."""

from __future__ import annotations

import hashlib
import json
import os
import socket
import subprocess
import time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
OUT = os.path.join(HERE, "boundary_evidence2.json")
B7 = os.path.join(ROOT, "modules", "模块0_核适配层", "data", "b7")
LOGS = os.path.join(ROOT, "modules", "模块0_核适配层", "data", "logs")
DATA = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "data")
BRIDGE_LOG = os.path.join(LOGS, "bridge.log")

BEFORE_SHA = "D6F3D179C838F49B27FBF5EDF0A695F1B3CFAB2E7DBF65D2574F2B0CB266EA28"
BEFORE_PID = 37608


def port_state(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.settimeout(0.3)
        if s.connect_ex(("127.0.0.1", port)) != 0:
            return {"port": port, "listening": False}
    finally:
        s.close()
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "(Get-NetTCPConnection -LocalPort %d -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1).OwningProcess" % port],
                         capture_output=True, text=True)
    pid = out.stdout.strip()
    return {"port": port, "listening": True, "pid": int(pid) if pid.isdigit() else None}


def proc_info(pid):
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "$p=Get-CimInstance Win32_Process -Filter 'ProcessId=%d'; if($p){$p.Name+'|'+$p.CreationDate+'|'+$p.ParentProcessId+'|'+$p.CommandLine}" % pid],
                         capture_output=True, text=True)
    raw = out.stdout.strip()
    if not raw:
        return {"pid": pid, "alive": False}
    parts = raw.split("|", 3)
    return {"pid": pid, "alive": True, "name": parts[0], "start": parts[1],
            "ppid": int(parts[2]) if parts[2].isdigit() else None,
            "cmd": parts[3] if len(parts) > 3 else None}


def file_state(path):
    if not os.path.exists(path):
        return {"path": path, "exists": False}
    st = os.stat(path)
    return {"path": path, "exists": True,
            "mtime": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="milliseconds"),
            "mtime_ns": int(st.st_mtime_ns), "size": st.st_size}


def fingerprint_lock():
    p = os.path.join(B7, "shard.lock")
    data = open(p, "rb").read() if os.path.exists(p) else b""
    doc = None
    try:
        doc = json.loads(data.decode("utf-8"))
    except Exception:
        pass
    return {
        "file": file_state(p),
        "sha256": hashlib.sha256(data).hexdigest() if data else None,
        "pid": doc.get("pid") if isinstance(doc, dict) else None,
        "content": data.decode("utf-8", "replace"),
    }


def scan_bridge_log():
    found = {"old_bridge_last": None, "new_bridge_start": None,
             "b7_worker_starts": [], "event_503": [], "session_resume": []}
    if not os.path.exists(BRIDGE_LOG):
        return found
    with open(BRIDGE_LOG, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    for i, line in enumerate(lines):
        if "B7 ldr" in line and "workerPid" in line:
            found["b7_worker_starts"].append({"line": i + 1, "text": line.strip()[:240]})
        if "after_seq=72" in line and " 503 " in line:
            found["event_503"].append({"line": i + 1, "text": line.strip()[:240]})
        if "after_seq=1 " in line and " 200 " in line and "01:33:37" in line:
            found["session_resume"].append({"line": i + 1, "text": line.strip()[:240]})
        if "01:33:06,757" in line:
            found["old_bridge_last"] = {"line": i + 1, "text": line.strip()[:240]}
        if "01:33:10,022" in line and "persisted mode" in line:
            found["new_bridge_start"] = {"line": i + 1, "text": line.strip()[:240]}
    return found


def main():
    ev = {
        "collected_at": datetime.now().isoformat(timespec="seconds"),
        "ports": [port_state(p) for p in (23336, 8770, 8779, 4901, 24190, 24191)],
        "processes": [proc_info(p) for p in (37500, 38020, 37608, 39180, 9880, 24204, 35856)],
        "repair_file_mtimes": {
            name: file_state(os.path.join(ROOT, name))
            for name in (
                r"modules\模块i_EurekaProkaryon\session\http_api.py",
                r"modules\模块i_EurekaProkaryon\session\router.py",
                r"modules\模块i_EurekaProkaryon\session\execution.py",
                r"modules\模块0_核适配层\u0_http_bridge.py",
                r"modules\模块0_核适配层\u0_kernel_adapter.py",
                r"modules\模块0_核适配层\b7_shared_guard.py",
                r"modules\模块0_核适配层\b7_protocol.py",
                r"modules\模块0_核适配层\b7_worker.py",
                r"modules\模块0_核适配层\u0_bridge_standalone.py",
            )
        },
        "shard_lock_after_tests": fingerprint_lock(),
        "shard_lock_expected_before": {"sha256": BEFORE_SHA, "pid": BEFORE_PID},
        "shard_lock_unchanged": None,
        "b7_status_json": file_state(os.path.join(B7, "status.json")),
        "b7_dev_322_exists": os.path.isdir(os.path.join(ROOT, "modules", "模块0_核适配层", "data", "b7-dev-322")),
        "shared_db": {
            "truth_eureka.db": file_state(os.path.join(DATA, "truth_eureka.db")),
            "cold.db": file_state(os.path.join(DATA, "cold.db")),
        },
        "kernel_instance": None,
        "bridge_instance": None,
        "bridge_log": scan_bridge_log(),
    }
    try:
        ev["kernel_instance"] = json.load(open(os.path.join(LOGS, "kernel_instance.json"), encoding="utf-8"))
    except Exception as exc:
        ev["kernel_instance"] = {"error": str(exc)}
    try:
        ev["bridge_instance"] = json.load(open(os.path.join(LOGS, "bridge_instance.json"), encoding="utf-8"))
    except Exception as exc:
        ev["bridge_instance"] = {"error": str(exc)}
    after = ev["shard_lock_after_tests"]
    ev["shard_lock_unchanged"] = (str(after["sha256"]).lower() == BEFORE_SHA.lower()
                                  and after["pid"] == BEFORE_PID)
    status_path = os.path.join(B7, "status.json")
    m1 = os.stat(status_path).st_mtime_ns if os.path.exists(status_path) else None
    time.sleep(3)
    m2 = os.stat(status_path).st_mtime_ns if os.path.exists(status_path) else None
    ev["b7_status_heartbeat"] = {"mtime_ns_1": m1, "mtime_ns_2": m2, "advanced": bool(m1 and m2 and m2 > m1)}
    cutoff = datetime(2026, 12, 4, 23, 30, 0).timestamp()
    pubs = []
    for base, _d, files in os.walk(os.path.join(ROOT, "public")):
        for n in files:
            p = os.path.join(base, n)
            try:
                st = os.stat(p)
            except OSError:
                continue
            if st.st_mtime > cutoff:
                pubs.append({"path": p, "mtime": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")})
    ev["public_after_2330"] = pubs
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(ev, f, ensure_ascii=False, indent=2)
    print(OUT)


if __name__ == "__main__":
    main()
