"""Start (or recover) the dev-58 prokaryon kernel on 23336 with the new core code.

PowerShell-free by design: the earlier `restart_dev58_kernel.py` used
`Get-NetTCPConnection` which can hang for tens of seconds, blowing the code-level
wall during the kill-wait loop after the old kernel was already down. This script
uses only fast socket/health probes:
  - abort if 23336 is already LISTENING (never double-start / hijack);
  - build the same env as start_dev; spawn; wait `/healthz` (60s deadline, 20s stall);
  - write the sidecar; verify the rest of the stack (bridge 8770 / vite 5231 /
    cdp 9391 / api 23391) is still healthy;
  - global watchdog 100s, finally kills only the newly spawned PID on failure.
"""

from __future__ import annotations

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
GLOBAL_DEADLINE_S = 100.0
HEALTH_DEADLINE_S = 60.0
STALL_S = 20.0
RUNTIME_PORTS = os.path.join(_REPO, "test_reports", f"runtime_ports_{TAG}.json")


def _print(obj) -> None:
    print(obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False), flush=True)


def _timer_exit(seconds: float) -> None:
    def _fire() -> None:
        sys.stderr.write(f"\n[WALL] start exceeded {seconds:.0f}s -> abort\n")
        os._exit(9)

    t = threading.Timer(max(1.0, seconds), _fire)
    t.daemon = True
    t.start()


def _health_ok(port: int, timeout_s: float = 3.0) -> bool:
    try:
        with urllib.request.urlopen(
                f"http://127.0.0.1:{int(port)}/healthz", timeout=timeout_s) as r:
            return 200 <= int(r.status) < 300
    except Exception:
        return False


def _listening(port: int, timeout_s: float = 1.0) -> bool:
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
    _timer_exit(GLOBAL_DEADLINE_S)
    ports = _read_ports()
    _print({"phase": "expect", "kernel_port": PORT, "stack_ports": ports})

    if _listening(PORT):
        _print("BLOCKED: 23336 is already LISTENING; refusing to double-start")
        return 2

    # Resolve provider/env (key only goes into env, never logged/on disk).
    env = dict(os.environ)
    provider = sd.read_provider_config()
    paths = sd.resolve_prokaryon_paths(TAG, env)
    kenv = sd.build_prokaryon_kernel_env(
        env, PORT, paths["truth_db"], provider, paths["contract_path"], paths["model_ref"])
    bridge_port = str(ports.get("bridge") or 8770)
    kenv.setdefault("EUREKA_BRIDGE_PORT", bridge_port)
    kenv.setdefault("EUREKA_BRIDGE_BASE_URL", f"http://127.0.0.1:{bridge_port}")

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
                _print("ERROR: new kernel stalled (no health within 20s)")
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

    bridge = int(ports.get("bridge") or 8770)
    vite = int(ports.get("vite") or 5231)
    cdp = int(ports.get("cdp") or 9391)
    api = int(ports.get("api") or 23391)
    stack = {
        "kernel_healthz": _health_ok(PORT),
        "bridge_healthz": _health_ok(bridge),
        "vite_open": _listening(vite),
        "cdp_open": _listening(cdp),
        "api_open": _listening(api),
    }
    _print({"phase": "after", "new": payload, "stack": stack})
    return 0 if all(stack.values()) else 7


if __name__ == "__main__":
    raise SystemExit(main())
