# -*- coding: utf-8 -*-
"""P1 deployment-after read-only probe (verify4).

Endpoints 3x, 60s pid/health stability, log error scan, lock/ledger state.
No writes to product/shared; no restart.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
OUT = os.path.join(HERE, "p1_deploy_probe.json")

KERNEL = 23336
BRIDGE = 8770
PIDS = {"kernel": 24380, "bridge": 16988, "app": 844, "hsg": 5972}
KERNEL_LOG = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "data", "logs", "kernel.log")
BRIDGE_LOG = os.path.join(ROOT, "modules", "模块0_核适配层", "data", "logs", "bridge.log")
EVENTS = os.path.join(ROOT, "modules", "模块1_治理事件日志", "data", "events.jsonl")
EVENTS_LOCK = EVENTS + ".lock"
SUBMISSIONS = os.path.join(ROOT, "modules", "模块3_控制面闸门", "data", "submission_events.jsonl")


def get(port, path, timeout=15.0):
    t = time.perf_counter()
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            return {"path": path, "ms": round((time.perf_counter() - t) * 1000.0, 2),
                    "status": int(resp.status), "bytes": len(body),
                    "timeout": False, "error": None, "body": body}
    except urllib.error.HTTPError as exc:
        body = exc.read()
        return {"path": path, "ms": round((time.perf_counter() - t) * 1000.0, 2),
                "status": int(exc.code), "bytes": len(body),
                "timeout": False, "error": "http_error", "body": body}
    except Exception as exc:  # noqa: BLE001
        return {"path": path, "ms": round((time.perf_counter() - t) * 1000.0, 2),
                "status": None, "bytes": 0, "timeout": True,
                "error": "%s: %s" % (type(exc).__name__, exc), "body": b""}


def shape(path, parsed):
    if not isinstance(parsed, dict):
        return None
    if path == "/session/status":
        return {"n_total": len(parsed), "n_busy": sum(
            1 for v in parsed.values() if isinstance(v, dict) and v.get("type") == "busy")}
    if path == "/session?limit=1":
        ss = parsed.get("sessions")
        return {"keys": sorted(parsed.keys()), "n_sessions": len(ss) if isinstance(ss, list) else None}
    if path == "/api/session/status":
        data = parsed.get("data")
        return {"data_is_list": isinstance(data, list), "data_len": len(data) if isinstance(data, list) else None}
    if path == "/api/session/active":
        data = parsed.get("data")
        return {"data_keys": sorted(data.keys()) if isinstance(data, dict) else None,
                "source": data.get("source") if isinstance(data, dict) else None,
                "stale": data.get("stale") if isinstance(data, dict) else None}
    if path == "/healthz":
        return {"keys": sorted(parsed.keys())}
    return None


def proc_alive(pid):
    try:
        import psutil
        return psutil.pid_exists(pid)
    except Exception:
        return None


def file_state(path):
    if not os.path.exists(path):
        return {"path": path, "exists": False}
    st = os.stat(path)
    return {"path": path, "exists": True,
            "mtime": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
            "size": st.st_size}


def scan_lines(lines):
    pats = ["ModuleNotFoundError", "Traceback", "ManifestError", "LedgerLockTimeoutError",
            "shard_lock", "lock error", "ERROR"]
    counts = {p: 0 for p in pats}
    samples = {p: [] for p in pats}
    for line in lines:
        for p in pats:
            if p in line:
                counts[p] += 1
                if len(samples[p]) < 3:
                    samples[p].append(line.strip()[:220])
    return {p: {"count": counts[p], "samples": samples[p]} for p in pats}


def scan_kernel_log(path):
    if not os.path.exists(path):
        return {"path": path, "exists": False}
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    return {"path": path, "exists": True, "lines": len(lines), "patterns": scan_lines(lines)}


def scan_bridge_tail(path, n=8000):
    if not os.path.exists(path):
        return {"path": path, "exists": False}
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    tail = lines[-n:]
    # only deployment window (>=15:50) for attribution
    window = [ln for ln in tail if re.search(r"2026-12-05 (15:5[0-9]|1[6-9]:)", ln)]
    return {"path": path, "exists": True, "tail_lines": len(tail),
            "window_lines": len(window), "patterns": scan_lines(window)}


def main():
    result = {"collected_at": datetime.now().isoformat(timespec="seconds"),
              "kernel_port": KERNEL, "bridge_port": BRIDGE, "rounds": []}
    endpoints = [
        (KERNEL, "/healthz"), (KERNEL, "/session/status"), (KERNEL, "/session?limit=1"),
        (BRIDGE, "/healthz"), (BRIDGE, "/api/session/status"), (BRIDGE, "/api/session/active"),
    ]
    for rnd in range(3):
        row = {"round": rnd + 1, "samples": []}
        for port, path in endpoints:
            r = get(port, path)
            body = r.pop("body")
            rec = dict(r)
            try:
                parsed = json.loads(body.decode("utf-8"))
            except Exception:
                parsed = None
            rec["shape"] = shape(path, parsed)
            if path == "/healthz" and isinstance(parsed, dict):
                data = parsed.get("data") if isinstance(parsed.get("data"), dict) else parsed
                rec["kernelChannel"] = data.get("kernelChannel")
                kb = data.get("kernel_backend")
                rec["kernel_backend_state"] = kb.get("state") if isinstance(kb, dict) else None
            row["samples"].append(rec)
        result["rounds"].append(row)

    stability = []
    for i in range(4):
        kh = get(KERNEL, "/healthz", 8.0)
        bh = get(BRIDGE, "/healthz", 8.0)
        stability.append({
            "t_s": i * 20,
            "alive": {k: proc_alive(v) for k, v in PIDS.items()},
            "kernel_healthz": {"status": kh["status"], "ms": kh["ms"], "timeout": kh["timeout"]},
            "bridge_healthz": {"status": bh["status"], "ms": bh["ms"], "timeout": bh["timeout"]},
        })
        if i < 3:
            time.sleep(20)
    result["pid_stability_60s"] = stability

    result["files"] = {
        "kernel_log": file_state(KERNEL_LOG),
        "bridge_log": file_state(BRIDGE_LOG),
        "events_jsonl": file_state(EVENTS),
        "events_jsonl_lock": file_state(EVENTS_LOCK),
        "submission_events": file_state(SUBMISSIONS),
    }
    result["log_scan"] = {
        "kernel": scan_kernel_log(KERNEL_LOG),
        "bridge": scan_bridge_tail(BRIDGE_LOG),
    }
    codes = {}
    for row in result["rounds"]:
        for s in row["samples"]:
            codes[str(s["status"])] = codes.get(str(s["status"]), 0) + 1
    result["status_code_counts"] = codes
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(OUT)


if __name__ == "__main__":
    main()
