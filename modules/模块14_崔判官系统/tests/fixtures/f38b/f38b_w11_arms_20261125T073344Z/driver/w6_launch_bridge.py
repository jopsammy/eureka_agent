# -*- coding: utf-8 -*-
"""W6 bridge-only launcher: standalone bridge bound strictly to the private
prokaryon kernel (EUREKA_KERNEL_BACKEND=prokaryon -> no 4096 fallback).

Private paths under the run dir; private port; NO shared/bridge/Cherry touched.
No-window spawn.
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
MODULES = r"D:\eureka_agent\modules"
REPO = r"D:\eureka_agent"


def http_status(url, timeout=3.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return int(getattr(r, "status", 0))
    except Exception as exc:  # noqa: BLE001
        return "ERR:%s: %s" % (type(exc).__name__, exc)


def wait_health(url, deadline_s):
    started = time.monotonic(); last = None
    while time.monotonic() - started < deadline_s:
        last = http_status(url, 4.0)
        if isinstance(last, int) and 200 <= last < 300:
            return {"ok": True, "status": last, "elapsed_s": round(time.monotonic() - started, 3)}
        time.sleep(1.0)
    return {"ok": False, "status": last, "elapsed_s": round(time.monotonic() - started, 3)}


def tcp_free(host, port):
    s = None
    try:
        s = socket.create_connection((host, port), timeout=0.5)
        return False
    except OSError:
        return True
    finally:
        if s is not None:
            try:
                s.close()
            except Exception:  # noqa: BLE001
                pass


def _dump(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--kernel-port", type=int, required=True)
    ap.add_argument("--bridge-port", type=int, required=True)
    ap.add_argument("--model", default="Cherry-deepseek:deepseek-v4-flash")
    a = ap.parse_args(argv)
    rd = os.path.abspath(a.run_dir)
    logs = os.path.join(rd, "logs"); os.makedirs(logs, exist_ok=True)
    out = {"ts": int(time.time() * 1000), "kernel_port": a.kernel_port, "bridge_port": a.bridge_port}
    if a.bridge_port in (23333, 4096, 8770) or a.kernel_port in (23333, 4096, 8770):
        out["status"] = "BLOCKED"; out["reason"] = "reserved_port"
        _dump(os.path.join(logs, "bridge_launch_report.json"), out); return 3
    if not tcp_free("127.0.0.1", a.bridge_port):
        out["status"] = "BLOCKED"; out["reason"] = "bridge_port_in_use"
        _dump(os.path.join(logs, "bridge_launch_report.json"), out); return 3

    guard = os.path.join(logs, "bridge_guard.json")
    sidecar = os.path.join(logs, "bridge_instance.json")
    base = "http://127.0.0.1:%d" % a.kernel_port
    env = dict(os.environ)
    env.update({"PYTHONPATH": MODULES, "PYTHONUTF8": "1",
                "EUREKA_KERNEL_BACKEND": "prokaryon", "EUREKA_KERNEL_BASE_URL": base,
                "EUREKA_KERNEL_DEFAULT_MODEL": a.model})
    cmd = [sys.executable, "-m", "模块0_核适配层.u0_bridge_standalone",
           "--port", str(a.bridge_port), "--guard-path", guard, "--sidecar", sidecar,
           "--log-dir", logs, "--stderr", os.path.join(logs, "bridge_guard.stderr.log"),
           "--events", os.path.join(logs, "bridge_events.log"),
           "--env", "EUREKA_KERNEL_BACKEND=prokaryon",
           "--env", "EUREKA_KERNEL_BASE_URL=%s" % base,
           "--env", "EUREKA_KERNEL_DEFAULT_MODEL=%s" % a.model]
    lo = open(os.path.join(logs, "br_launcher.out.log"), "ab")
    le = open(os.path.join(logs, "br_launcher.err.log"), "ab")
    proc = subprocess.Popen(cmd, cwd=REPO, env=env, stdout=lo, stderr=le,
                            stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
    out["guard_pid"] = proc.pid; out["cmd"] = cmd
    h = wait_health("http://127.0.0.1:%d/healthz" % a.bridge_port, 60.0)
    out["health"] = h
    if not h["ok"]:
        out["status"] = "BLOCKED"; out["reason"] = "bridge_health_fail"
        try:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                           creationflags=NO_WINDOW, capture_output=True)
        except Exception:  # noqa: BLE001
            pass
        _dump(os.path.join(logs, "bridge_launch_report.json"), out); return 3
    time.sleep(1.0)
    sc = {}
    try:
        with open(sidecar, "r", encoding="utf-8-sig") as fh:
            sc = json.load(fh)
    except Exception:  # noqa: BLE001
        sc = {}
    out["status"] = "PASS"
    out["bridge_child_pid"] = sc.get("pid")
    out["sidecar"] = {k: sc.get(k) for k in ("pid", "bridgePort", "kernelBaseUrl", "kernelChannel")}
    _dump(os.path.join(logs, "bridge_launch_report.json"), out)
    _dump(os.path.join(logs, "pids.json"), {
        "guard_pid": proc.pid, "bridge_child_pid": sc.get("pid"),
        "bridge_port": a.bridge_port, "kernel_port": a.kernel_port,
        "guard_path": guard, "sidecar": sidecar})
    print(json.dumps({"status": "PASS", "guard_pid": proc.pid,
                      "bridge_child_pid": sc.get("pid"), "bridge_port": a.bridge_port,
                      "kernel_port": a.kernel_port}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
