# -*- coding: utf-8 -*-
"""Launch f34_e guard under `--watch` (bounded supervisor) for an isolated full instance.

W3/G5 smoke helper. Spawns a detached `--watch` supervisor which itself launches/keeps
the guard alive. Writes supervisor pid + log into the given evidence dir so the caller can
kill exactly that supervisor at closeout (before `start_dev --stop`).

Usage:
  python launch_guard_watch.py --offset 301 --evidence-dir <dir> \
      [--window-ms 8000] [--tick-ms 1000] [--canonical-port 23637] [--bridge-port 9071]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

ROOT = r"D:\eureka_agent"
MOD0 = os.path.join(ROOT, "modules", "模块0_核适配层")
if MOD0 not in sys.path:
    sys.path.insert(0, MOD0)
if os.path.join(ROOT, "modules") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT, "modules"))

import guardian_config  # noqa: E402

DETACHED_FLAGS = 0x00000008 | 0x00000200 | 0x08000000  # DETACHED|NEW_GROUP|NO_WINDOW


def build_argv(offset: int, evidence_dir: str, window_ms: int, tick_ms: int,
               canonical_port: int | None, bridge_port: int | None) -> list[str]:
    inst = os.path.join(ROOT, "test_reports", "instances", "dev-%d" % offset)
    paths = guardian_config.instance_guard_env(ROOT, "dev-%d" % offset)
    lease = paths["EUREKA_KERNEL_LEASE_PATH"]
    sidecar = paths["EUREKA_BRIDGE_SIDECAR_PATH"]
    agents_db = paths["EUREKA_F34_AGENTS_DB"]
    main_action = os.path.join(MOD0, "data", "logs", "f34e_main_action.json")
    # bridgePort explicit via sidecar; canonical-port = kernel port
    if canonical_port is None:
        lease_data = {}
        try:
            with open(lease, "r", encoding="utf-8-sig") as fh:
                lease_data = json.load(fh)
        except Exception:  # noqa: BLE001
            lease_data = {}
        canonical_port = int(lease_data.get("actualPort") or (23336 + offset))
    script = os.path.join(MOD0, "f34_eureka_guard_standalone.py")
    argv = [
        sys.executable, "-u", script, "--watch",
        "--lease", lease,
        "--events", paths["EUREKA_F34_GUARD_EVENTS_PATH"],
        "--heartbeat", paths["EUREKA_F34_GUARD_HEARTBEAT_PATH"],
        "--pidfile", paths["EUREKA_F34_GUARD_PIDFILE_PATH"],
        "--log", paths["EUREKA_F34_GUARD_LOG_PATH"],
        "--shared-lock", paths["EUREKA_F34_GUARD_SHARED_LOCK_PATH"],
        "--window-ms", str(window_ms),
        "--tick-ms", str(tick_ms),
        "--stale-factor", "3",
        "--canonical-port", str(canonical_port),
        "--kernel-protocol", "prokaryon",
        "--root-mode", "strict",
        "--max-root-attempts", "42",
        "--max-iterations", "0",
        "--deadline-s", "0.0",
        "--rss-limit-mb", "1024",
        "--min-avail-mb", "6144",
        "--bridge-sidecar", sidecar,
        "--bridge-timeout", "3.0",
        "--grace-ms", "1000",
        "--confirm-ms", "2000",
        "--scope-directory", ROOT,
        "--agents-db", agents_db,
        "--main-action-sidecar", main_action,
        "--main-action-timeout", "2.0",
        "--eureka-agent", "eureka",
        "--repacing-retry-ms", "5000",
        "--watch-interval-s", "2",
        "--watch-miss-threshold", "2",
        "--watch-max-restarts", "5",
    ]
    _ = inst  # instance derived by env; kept for readability
    return argv


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offset", type=int, required=True)
    ap.add_argument("--evidence-dir", required=True)
    ap.add_argument("--window-ms", type=int, default=8000)
    ap.add_argument("--tick-ms", type=int, default=1000)
    ap.add_argument("--canonical-port", type=int, default=None)
    ap.add_argument("--bridge-port", type=int, default=None)
    ns = ap.parse_args()
    os.makedirs(ns.evidence_dir, exist_ok=True)
    argv = build_argv(ns.offset, ns.evidence_dir, ns.window_ms, ns.tick_ms,
                      ns.canonical_port, ns.bridge_port)
    log_path = os.path.join(ns.evidence_dir, "watch_supervisor.log")
    out = open(log_path, "a", encoding="utf-8")
    try:
        proc = subprocess.Popen(argv, cwd=ROOT, stdin=subprocess.DEVNULL,
                                stdout=out, stderr=subprocess.STDOUT,
                                creationflags=DETACHED_FLAGS, close_fds=True)
    finally:
        out.close()
    pid_path = os.path.join(ns.evidence_dir, "watch_supervisor.pid")
    with open(pid_path, "w", encoding="utf-8") as fh:
        fh.write(str(proc.pid))
    print(json.dumps({"ok": True, "supervisor_pid": proc.pid, "log": log_path,
                      "pid_file": pid_path, "argv": argv}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
