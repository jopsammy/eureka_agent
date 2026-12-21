# -*- coding: utf-8 -*-
"""W9-C standalone bridge bound strictly to the private prokaryon kernel (24817).
EUREKA_KERNEL_BACKEND=prokaryon -> no shared 4096 fallback. No-window.
Exposes launch_bridge(...) for crash-class relaunch."""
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
REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
BRIDGE_MOD = "模块0_核适配层.u0_bridge_standalone"


def http_status(url, timeout=3.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return int(getattr(r, "status", 0))
    except Exception as exc:  # noqa: BLE001
        return "ERR:%s" % type(exc).__name__


def wait_health(url, deadline_s):
    started = time.monotonic(); last = None
    while time.monotonic() - started < deadline_s:
        last = http_status(url, 4.0)
        if isinstance(last, int) and 200 <= last < 300:
            return {"ok": True, "status": last, "elapsed_s": round(time.monotonic() - started, 3)}
        time.sleep(0.5)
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


def _read_json(path):
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return {}


def launch_bridge(run_dir, kernel_port, bridge_port, model="Cherry-deepseek:deepseek-v4-flash",
                  tag="main"):
    rd = os.path.abspath(run_dir)
    logs = os.path.join(rd, "logs"); os.makedirs(logs, exist_ok=True)
    if bridge_port in (23333, 4096, 8770) or kernel_port in (23333, 4096, 8770):
        return {"status": "BLOCKED", "reason": "reserved_port"}
    if not tcp_free("127.0.0.1", bridge_port):
        return {"status": "BLOCKED", "reason": "bridge_port_in_use"}
    guard = os.path.join(logs, "bridge_guard_%s.json" % tag)
    sidecar = os.path.join(logs, "bridge_instance_%s.json" % tag)
    base = "http://127.0.0.1:%d" % kernel_port
    env = dict(os.environ)
    env.update({"PYTHONPATH": MODULES, "PYTHONUTF8": "1",
                "EUREKA_KERNEL_BACKEND": "prokaryon", "EUREKA_KERNEL_BASE_URL": base,
                "EUREKA_KERNEL_DEFAULT_MODEL": model})
    cmd = [sys.executable, "-m", BRIDGE_MOD, "--port", str(bridge_port),
           "--guard-path", guard, "--sidecar", sidecar, "--log-dir", logs,
           "--stderr", os.path.join(logs, "bridge_guard_%s.stderr.log" % tag),
           "--events", os.path.join(logs, "bridge_events_%s.log" % tag),
           "--env", "EUREKA_KERNEL_BACKEND=prokaryon",
           "--env", "EUREKA_KERNEL_BASE_URL=%s" % base,
           "--env", "EUREKA_KERNEL_DEFAULT_MODEL=%s" % model]
    lo = open(os.path.join(logs, "br_launcher_%s.out.log" % tag), "ab")
    le = open(os.path.join(logs, "br_launcher_%s.err.log" % tag), "ab")
    proc = subprocess.Popen(cmd, cwd=REPO, env=env, stdout=lo, stderr=le,
                            stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
    out = {"ts": int(time.time() * 1000), "guard_pid": proc.pid, "cmd": cmd,
           "kernel_port": kernel_port, "bridge_port": bridge_port, "tag": tag}
    h = wait_health("http://127.0.0.1:%d/healthz" % bridge_port, 45.0)
    out["health"] = h
    if not h["ok"]:
        out["status"] = "BLOCKED"; out["reason"] = "bridge_health_fail"
        try:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                           creationflags=NO_WINDOW, capture_output=True)
        except Exception:  # noqa: BLE001
            pass
        _dump(os.path.join(logs, "bridge_launch_report_%s.json" % tag), out); return out
    time.sleep(0.8)
    sc = _read_json(sidecar)
    out["status"] = "PASS"; out["bridge_child_pid"] = sc.get("pid")
    out["sidecar"] = {k: sc.get(k) for k in ("pid", "bridgePort", "kernelBaseUrl", "kernelChannel")}
    _dump(os.path.join(logs, "bridge_launch_report_%s.json" % tag), out)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--kernel-port", type=int, default=24816)
    ap.add_argument("--bridge-port", type=int, default=24817)
    ap.add_argument("--model", default="Cherry-deepseek:deepseek-v4-flash")
    ap.add_argument("--tag", default="main")
    a = ap.parse_args(argv)
    out = launch_bridge(a.run_dir, a.kernel_port, a.bridge_port, a.model, a.tag)
    print(json.dumps({k: out.get(k) for k in ("status", "reason", "guard_pid",
                                              "bridge_child_pid", "bridge_port", "kernel_port")}))
    return 0 if out.get("status") == "PASS" else 3


if __name__ == "__main__":
    raise SystemExit(main())
