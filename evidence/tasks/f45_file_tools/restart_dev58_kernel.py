"""Precisely restart the dev-58 prokaryon kernel (port 23336) with new code.

Discipline:
- Only the exact PID that owns 23336 (and whose cmdline is session/server.py) is
  killed (`taskkill /PID <pid> /T /F`). Never kills 4096 / other branches.
- Reuses start_dev's env builder so provider key/model wiring matches the launcher.
- Bounded waits (health <=90s, stall detection), finally prints the new sidecar facts.

Usage: python test_reports/f45_file_tools/restart_dev58_kernel.py --expect-pid 13040
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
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


def _health_ok(port: int, timeout_s: float = 3.0) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{int(port)}/healthz", timeout=timeout_s) as r:
            return 200 <= int(r.status) < 300
    except Exception:
        return False


def _owner(port: int) -> int:
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         f"(Get-NetTCPConnection -State Listen -LocalPort {int(port)} -ErrorAction SilentlyContinue "
         f"| Select-Object -ExpandProperty OwningProcess -Unique) -join ','"],
        capture_output=True, text=True, creationflags=_NO_WINDOW,
        encoding="utf-8", errors="replace")
    raw = (out.stdout or "").strip()
    return int(raw.split(",")[0]) if raw else 0


def _cmdline(pid: int) -> str:
    out = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         f"(Get-CimInstance Win32_Process -Filter 'ProcessId={int(pid)}').CommandLine"],
        capture_output=True, text=True, creationflags=_NO_WINDOW,
        encoding="utf-8", errors="replace")
    return (out.stdout or "").strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--expect-pid", type=int, default=0)
    args = ap.parse_args()

    owner = _owner(PORT)
    print(json.dumps({"phase": "before", "port": PORT, "owner": owner}), flush=True)
    if owner == 0:
        print("ERROR: port 23336 has no owner; refusing to start new core", flush=True)
        return 2
    if args.expect_pid and owner != args.expect_pid:
        print(f"ERROR: owner {owner} != expected {args.expect_pid}; abort", flush=True)
        return 2
    cmd = _cmdline(owner)
    if "server.py" not in cmd or "EurekaProkaryon" not in cmd.replace("ģ��", "模块"):
        # cmdline may be mojibake; also accept the port/db signature
        if "--port 23336" not in cmd:
            print(f"ERROR: owner cmdline is not prokaryon server: {cmd!r}", flush=True)
            return 2

    # Resolve provider/env BEFORE killing, so a bad credential never leaves the
    # instance without a kernel.
    env = dict(os.environ)
    provider = sd.read_provider_config()
    paths = sd.resolve_prokaryon_paths(TAG, env)
    kenv = sd.build_prokaryon_kernel_env(
        env, PORT, paths["truth_db"], provider, paths["contract_path"], paths["model_ref"])

    subprocess.run(["taskkill", "/PID", str(owner), "/T", "/F"],
                   capture_output=True, creationflags=_NO_WINDOW)
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline and _owner(PORT) != 0:
        time.sleep(0.25)
    if _owner(PORT) != 0:
        print("ERROR: old kernel port 23336 still owned after kill", flush=True)
        return 3

    proc = sd._spawn_prokaryon_server(kenv, PORT, paths["truth_db"], paths["log_path"])
    started = datetime.now().astimezone().isoformat()

    deadline = time.monotonic() + sd.PROKARYON_WAIT_DEADLINE_S
    last_progress = time.monotonic()
    healthy = False
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            print(f"ERROR: new kernel exited early rc={proc.returncode}", flush=True)
            return 4
        if _health_ok(PORT):
            healthy = True
            break
        if time.monotonic() - last_progress > sd.PROKARYON_WAIT_STALL_S:
            print("ERROR: new kernel stalled (no health within 30s)", flush=True)
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                           capture_output=True, creationflags=_NO_WINDOW)
            return 5
        time.sleep(0.5)

    if not healthy:
        print("ERROR: new kernel health timeout", flush=True)
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                       capture_output=True, creationflags=_NO_WINDOW)
        return 6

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
    print(json.dumps({"phase": "after", "old_pid": owner, "new": payload}, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
