# -*- coding: utf-8 -*-
"""W5-A private stack launcher (isolated kernel + standalone bridge).

Spawns a PRIVATE opencode kernel (opencode serve --port K) and a PRIVATE
standalone bridge bound strictly to that kernel (EUREKA_KERNEL_BACKEND=prokaryon,
so it NEVER falls back to the shared 4096 kernel). Records PIDs + sha256 for
provenance. Does not touch 23333 / shared kernel / shared bridge / other stacks.

No-window spawn (creationflags=0x08000000). Code-level deadlines only.
"""
from __future__ import annotations

import argparse
import hashlib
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
OPENCODE_EXE = r"D:\eureka_agent\opencode\packages\opencode\dist\opencode-windows-x64\bin\opencode.exe"


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()


def http_status(url: str, timeout: float = 3.0):
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(getattr(resp, "status", 0))
    except Exception as exc:  # noqa: BLE001
        return "ERR:%s: %s" % (type(exc).__name__, exc)


def wait_health(url: str, deadline_s: float, label: str) -> dict:
    started = time.monotonic()
    last = None
    while time.monotonic() - started < deadline_s:
        last = http_status(url, timeout=4.0)
        if isinstance(last, int) and 200 <= last < 300:
            return {"ok": True, "status": last, "elapsed_s": round(time.monotonic() - started, 3)}
        time.sleep(1.0)
    return {"ok": False, "status": last, "elapsed_s": round(time.monotonic() - started, 3)}


def tcp_free(host: str, port: int) -> bool:
    s = None
    try:
        s = socket.create_connection((host, port), timeout=0.5)
        return False  # something is listening
    except OSError:
        return True
    finally:
        if s is not None:
            try:
                s.close()
            except Exception:  # noqa: BLE001
                pass


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--kernel-port", type=int, required=True)
    ap.add_argument("--bridge-port", type=int, required=True)
    ap.add_argument("--model", default="Cherry-deepseek:deepseek-flash")
    args = ap.parse_args(argv)
    run_dir = os.path.abspath(args.run_dir)
    logs = os.path.join(run_dir, "logs")
    os.makedirs(logs, exist_ok=True)
    out = {"ts": int(time.time() * 1000), "run_dir": run_dir,
           "kernel_port": args.kernel_port, "bridge_port": args.bridge_port,
           "model": args.model}

    # Pre-spawn: ports must be free, and must NOT be shared ports.
    for p in (args.kernel_port, args.bridge_port):
        if p in (23333, 4096, 8770):
            out["status"] = "BLOCKED"
            out["reason"] = "refused_reserved_port:%d" % p
            _dump(os.path.join(logs, "launch_report.json"), out)
            return 3
    if not tcp_free("127.0.0.1", args.kernel_port):
        out["status"] = "BLOCKED"; out["reason"] = "kernel_port_in_use:%d" % args.kernel_port
        _dump(os.path.join(logs, "launch_report.json"), out); return 3
    if not tcp_free("127.0.0.1", args.bridge_port):
        out["status"] = "BLOCKED"; out["reason"] = "bridge_port_in_use:%d" % args.bridge_port
        _dump(os.path.join(logs, "launch_report.json"), out); return 3

    if not os.path.isfile(OPENCODE_EXE):
        out["status"] = "BLOCKED"; out["reason"] = "opencode_exe_missing"
        _dump(os.path.join(logs, "launch_report.json"), out); return 3

    # ---- spawn private kernel ----
    k_out = open(os.path.join(logs, "kernel.stdout.log"), "wb")
    k_err = open(os.path.join(logs, "kernel.stderr.log"), "wb")
    kernel_proc = subprocess.Popen(
        [OPENCODE_EXE, "serve", "--port", str(args.kernel_port)],
        cwd=REPO, stdout=k_out, stderr=k_err, stdin=subprocess.DEVNULL,
        creationflags=NO_WINDOW,
    )
    out["kernel"] = {"pid": kernel_proc.pid, "port": args.kernel_port,
                     "exe": OPENCODE_EXE, "exe_sha256": sha256_file(OPENCODE_EXE),
                     "cmd": [OPENCODE_EXE, "serve", "--port", str(args.kernel_port)]}
    kh = wait_health("http://127.0.0.1:%d/api/health" % args.kernel_port, 60.0, "kernel")
    out["kernel"]["health"] = kh
    if not kh["ok"]:
        out["status"] = "BLOCKED"; out["reason"] = "kernel_health_fail"
        _kill(kernel_proc.pid)
        _dump(os.path.join(logs, "launch_report.json"), out); return 3

    # ---- spawn private standalone bridge (strict prokaryon -> private kernel) ----
    guard_path = os.path.join(logs, "bridge_guard.json")
    sidecar = os.path.join(logs, "bridge_instance.json")
    base_url = "http://127.0.0.1:%d" % args.kernel_port
    env = dict(os.environ)
    env["PYTHONPATH"] = MODULES
    env["PYTHONUTF8"] = "1"
    env["EUREKA_KERNEL_BACKEND"] = "prokaryon"
    env["EUREKA_KERNEL_BASE_URL"] = base_url
    env["EUREKA_KERNEL_DEFAULT_MODEL"] = args.model
    cmd = [sys.executable, "-m", "模块0_核适配层.u0_bridge_standalone",
           "--port", str(args.bridge_port), "--guard-path", guard_path,
           "--sidecar", sidecar, "--log-dir", logs,
           "--stderr", os.path.join(logs, "bridge_guard.stderr.log"),
           "--events", os.path.join(logs, "bridge_events.log"),
           "--env", "EUREKA_KERNEL_BACKEND=prokaryon",
           "--env", "EUREKA_KERNEL_BASE_URL=%s" % base_url,
           "--env", "EUREKA_KERNEL_DEFAULT_MODEL=%s" % args.model]
    b_out = open(os.path.join(logs, "launcher.stdout.log"), "wb")
    b_err = open(os.path.join(logs, "launcher.stderr.log"), "wb")
    import shutil
    b_out.close(); b_err.close()
    launcher_log = open(os.path.join(logs, "launcher.stdout.log"), "ab")
    launcher_err = open(os.path.join(logs, "launcher.stderr.log"), "ab")
    bridge_proc = subprocess.Popen(cmd, cwd=REPO, env=env, stdout=launcher_log,
                                   stderr=launcher_err, stdin=subprocess.DEVNULL,
                                   creationflags=NO_WINDOW)
    out["bridge"] = {"guard_pid": bridge_proc.pid, "port": args.bridge_port,
                     "guard_path": guard_path, "sidecar": sidecar, "cmd": cmd,
                     "kernel_base_url": base_url, "kernel_backend": "prokaryon"}
    bh = wait_health("http://127.0.0.1:%d/healthz" % args.bridge_port, 60.0, "bridge")
    out["bridge"]["health"] = bh
    if not bh["ok"]:
        out["status"] = "BLOCKED"; out["reason"] = "bridge_health_fail"
        out["bridge"]["launcher_stderr_tail"] = _tail(os.path.join(logs, "launcher.stderr.log"))
        _kill(bridge_proc.pid, tree=True); _kill(kernel_proc.pid, tree=True)
        _dump(os.path.join(logs, "launch_report.json"), out); return 3

    # resolve bridge child pid from sidecar
    time.sleep(1.0)
    sc = _read_json(sidecar)
    out["bridge"]["sidecar_record"] = {k: sc.get(k) for k in
                                       ("pid", "bridgePort", "kernelBaseUrl", "kernelChannel")} if isinstance(sc, dict) else None
    out["bridge"]["bridge_child_pid"] = sc.get("pid") if isinstance(sc, dict) else None
    out["status"] = "PASS"
    _dump(os.path.join(logs, "launch_report.json"), out)
    _dump(os.path.join(logs, "pids.json"), {
        "kernel_pid": kernel_proc.pid, "guard_pid": bridge_proc.pid,
        "bridge_child_pid": out["bridge"]["bridge_child_pid"],
        "kernel_port": args.kernel_port, "bridge_port": args.bridge_port,
        "guard_path": guard_path, "sidecar": sidecar,
    })
    print(json.dumps({"status": "PASS", "kernel_pid": kernel_proc.pid,
                      "guard_pid": bridge_proc.pid,
                      "bridge_child_pid": out["bridge"]["bridge_child_pid"],
                      "kernel_port": args.kernel_port, "bridge_port": args.bridge_port}))
    return 0


def _kill(pid, tree=False):
    if not pid:
        return
    try:
        if tree:
            subprocess.run(["taskkill", "/PID", str(int(pid)), "/T", "/F"],
                           creationflags=NO_WINDOW, capture_output=True)
        else:
            subprocess.run(["taskkill", "/PID", str(int(pid)), "/F"],
                           creationflags=NO_WINDOW, capture_output=True)
    except Exception:  # noqa: BLE001
        pass


def _read_json(path):
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def _tail(path, n=2000):
    try:
        with open(path, "rb") as fh:
            data = fh.read()
        return data[-n:].decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return ""


def _dump(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    raise SystemExit(main())
