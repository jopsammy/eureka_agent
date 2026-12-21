"""Precisely restart the dev-58 prokaryon kernel (port 23336) to load new core code.

Discipline (AGENTS §4.13/§4.15/§4.16):
- Only the exact PID that owns 23336 (and whose cmdline is session/server.py) is killed
  (`taskkill /PID <pid> /T /F`). Never touches 4096 / 23333 / other branches.
- Provider/env is resolved BEFORE killing, so a bad credential never leaves the
  instance without a kernel.
- Reuses start_dev's env builder so provider key/model wiring matches the launcher.
- Code-level walls: global watchdog (110s), kill wait (20s), health deadline (80s),
  stall (30s), subprocess timeouts on every powershell probe. finally kills only the
  newly spawned PID on failure.
- After restart, verifies the rest of the dev-58 stack (bridge 8770, vite 5231,
  cdp 9391, api 23391) is still healthy — i.e. the full stack is intact and only the
  code-bearing kernel was reloaded.

Usage: python test_reports/f46_governance_entry/restart_dev58_kernel.py [--expect-pid N]
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from datetime import datetime

_REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _REPO not in sys.path:
    sys.path.insert(0, _REPO)

import start_dev as sd  # noqa: E402

PORT = 23336
TAG = "dev-58"
_NO_WINDOW = 0x08000000
GLOBAL_DEADLINE_S = 110.0
KILL_WAIT_S = 20.0
HEALTH_DEADLINE_S = 80.0
STALL_S = 30.0
PROBE_TIMEOUT_S = 12.0
RUNTIME_PORTS = os.path.join(_REPO, "test_reports", f"runtime_ports_{TAG}.json")


def _print(obj) -> None:
    print(obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False), flush=True)


def _timer_exit(seconds: float) -> None:
    def _fire() -> None:
        sys.stderr.write(f"\n[WALL] restart exceeded {seconds:.0f}s -> abort\n")
        os._exit(9)

    t = threading.Timer(max(1.0, seconds), _fire)
    t.daemon = True
    t.start()


def _ps(command: str) -> str:
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True, text=True, creationflags=_NO_WINDOW,
            encoding="utf-8", errors="replace", timeout=PROBE_TIMEOUT_S)
        return (out.stdout or "").strip()
    except subprocess.TimeoutExpired:
        return ""


def _owner(port: int) -> int:
    # netstat first: `Get-NetTCPConnection` can hang for tens of seconds, which
    # blew the code-level wall during the kill-wait loop (2026-11-17 incident).
    try:
        out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True,
                             text=True, creationflags=_NO_WINDOW, timeout=8,
                             encoding="utf-8", errors="replace")
        for line in (out.stdout or "").splitlines():
            parts = line.split()
            if len(parts) >= 5 and parts[1].endswith(f":{int(port)}") and parts[3] == "LISTENING":
                try:
                    return int(parts[4])
                except ValueError:
                    continue
    except subprocess.TimeoutExpired:
        pass
    # PowerShell fallback (single attempt, bounded)
    raw = _ps(f"(Get-NetTCPConnection -State Listen -LocalPort {int(port)} "
              f"-ErrorAction SilentlyContinue | Select-Object -ExpandProperty "
              f"OwningProcess -Unique) -join ','")
    try:
        return int(raw.split(",")[0]) if raw else 0
    except ValueError:
        return 0


def _cmdline(pid: int) -> str:
    return _ps(f"(Get-CimInstance Win32_Process -Filter 'ProcessId={int(pid)}').CommandLine")


def _health_ok(port: int, timeout_s: float = 3.0) -> bool:
    try:
        with urllib.request.urlopen(
                f"http://127.0.0.1:{int(port)}/healthz", timeout=timeout_s) as r:
            return 200 <= int(r.status) < 300
    except Exception:
        return False


def _tcp_ok(port: int, timeout_s: float = 2.0) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", int(port)), timeout=timeout_s):
            return True
    except OSError:
        return False


def _read_ports() -> dict:
    try:
        with open(RUNTIME_PORTS, "r", encoding="utf-8") as fh:
            return dict(json.load(fh).get("ports") or {})
    except Exception:
        return {}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--expect-pid", type=int, default=0)
    args = ap.parse_args()

    _timer_exit(GLOBAL_DEADLINE_S)
    ports = _read_ports()
    _print({"phase": "expect", "kernel_port": PORT, "stack_ports": ports})

    owner = _owner(PORT)
    _print({"phase": "before", "port": PORT, "owner": owner})
    if owner == 0:
        _print("ERROR: port 23336 has no owner; refusing to start a second kernel")
        return 2
    if args.expect_pid and owner != args.expect_pid:
        _print(f"ERROR: owner {owner} != expected {args.expect_pid}; abort")
        return 2
    cmd = _cmdline(owner)
    if "server.py" not in cmd and f"--port {PORT}" not in cmd:
        _print(f"ERROR: owner cmdline is not the prokaryon server: {cmd!r}")
        return 2

    # Resolve provider/env BEFORE killing.
    env = dict(os.environ)
    provider = sd.read_provider_config()
    paths = sd.resolve_prokaryon_paths(TAG, env)
    kenv = sd.build_prokaryon_kernel_env(
        env, PORT, paths["truth_db"], provider, paths["contract_path"], paths["model_ref"])

    subprocess.run(["taskkill", "/PID", str(owner), "/T", "/F"],
                   capture_output=True, creationflags=_NO_WINDOW, timeout=30)
    deadline = time.monotonic() + KILL_WAIT_S
    while time.monotonic() < deadline and _owner(PORT) != 0:
        time.sleep(0.25)
    if _owner(PORT) != 0:
        _print("ERROR: old kernel still owns 23336 after kill")
        return 3

    proc = sd._spawn_prokaryon_server(kenv, PORT, paths["truth_db"], paths["log_path"])
    started = datetime.now().astimezone().isoformat()
    deadline = time.monotonic() + HEALTH_DEADLINE_S
    last_progress = time.monotonic()
    healthy = False
    try:
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                _print(f"ERROR: new kernel exited early rc={proc.returncode}")
                return 4
            if _health_ok(PORT):
                healthy = True
                break
            if time.monotonic() - last_progress > STALL_S:
                _print("ERROR: new kernel stalled (no health within 30s)")
                return 5
            time.sleep(0.5)
        if not healthy:
            _print("ERROR: new kernel health timeout")
            return 6
    finally:
        if not healthy:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                           capture_output=True, creationflags=_NO_WINDOW, timeout=20)

    payload = {
        "pid": proc.pid,
        "port": PORT,
        "base_url": f"http://127.0.0.1:{PORT}",
        "truth_db": paths["truth_db"],
        "log_path": paths["log_path"],
        "owned": True,
        "reused": False,
        "startedAt": started,
    }
    sd.write_prokaryon_sidecar(paths["sidecar_path"], payload)

    # Full-stack health (other components untouched).
    bridge = int(ports.get("bridge") or 8770)
    vite = int(ports.get("vite") or 5231)
    cdp = int(ports.get("cdp") or 9391)
    api = int(ports.get("api") or 23391)
    stack = {
        "kernel_healthz": _health_ok(PORT),
        "bridge_healthz": _health_ok(bridge),
        "vite_open": _tcp_ok(vite),
        "cdp_open": _tcp_ok(cdp),
        "api_open": _tcp_ok(api),
    }
    _print({"phase": "after", "old_pid": owner, "new": payload, "stack": stack})
    return 0 if all(stack.values()) else 7


if __name__ == "__main__":
    raise SystemExit(main())
