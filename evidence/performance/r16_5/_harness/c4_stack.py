# -*- coding: utf-8 -*-
"""R16.5 C4 stack lifecycle (offset 68 / dedicated bridge 8778 / isolated kernel 23340).

New file. Reuses the N2 lifecycle functions from run_r165.py WITHOUT modifying them:
  start_kernel() / start_bridge() / start_dev() / preflight() / cleanup()
Only the arm root and the two launcher entrypoints are re-pointed to the C4 wrappers.

NOT a test (no measurement); the F40 adapter is used for the replay cases themselves.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(r"D:\eureka_agent")
HERE = pathlib.Path(__file__).resolve().parent
R165 = ROOT / "test_reports" / "r16_5"
ARMS = R165 / "arms"

os.environ["R155F_ARM"] = "C4"
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import run_r165 as R  # noqa: E402

# ---- re-point the arm/root (Windows is case-insensitive; keep the documented C4 name) --
R.ARM = "C4"
R.ARM_ROOT = ARMS / "C4"
R.OUT_ROOT = R.ARM_ROOT / "out"
R.RAW_ROOT = R.ARM_ROOT / "raw"
R.TRACE_DIR = R.ARM_ROOT / "trace"
R.EVIDENCE_ROOT = R.ARM_ROOT / "f40"
R.CASES_DIR = R.ARM_ROOT / "cases"
R.INSTRUMENT = R.ARM_ROOT / "instrument"
R.GATE = R.ARM_ROOT / "gate"
R.SMOKE = R.ARM_ROOT / "smoke"
R.STATE_PATH = R.ARM_ROOT / "state_r165.json"
R.PREFLIGHT_PATH = R.ARM_ROOT / "preflight.json"
R.LAUNCH_JSON = R.GATE / "launch_dev68.json"
R.KERNEL_LAUNCH = R.GATE / "kernel_launch.json"
R.DEV_LOG = R.ARM_ROOT / "logs" / "dev68_stdout.log"
R.BRIDGE_GUARD = R.GATE / "bridge_guard.json"
R.BRIDGE_LOG_DIR = R.ARM_ROOT / "bridge_logs"
R.BRIDGE_STDERR = R.ARM_ROOT / "logs" / "bridge_stderr_8778.log"
R.BRIDGE_EVENTS = R.ARM_ROOT / "logs" / "bridge_events_8778.log"
R.BRIDGE_STDOUT = R.ARM_ROOT / "logs" / "bridge_guard_stdout.log"
R.KERNEL_DATA = R.ARM_ROOT / "kernel-data"
R.TRUTH_DB = R.KERNEL_DATA / "truth_eureka.db"
R.CHERRY_DB = R.ARM_ROOT / "userData" / "Data" / "agents.db"
R.KERNEL_LAUNCHER = HERE / "c4_kernel_launcher.py"
R.LAUNCHER = HERE / "c4_dev_launcher.py"
R.STATE = R.read_json(R.STATE_PATH, {}) or {}
if not isinstance(R.STATE, dict):
    R.STATE = {}
R.STATE.setdefault("pids", {})
_kl = R.read_json(R.KERNEL_LAUNCH, {}) or {}
if isinstance(_kl, dict) and _kl.get("value") == "READY":
    R.STATE["pids"].setdefault("kernel_pid", (_kl.get("kernel") or {}).get("pid"))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--provision", action="store_true")
    ap.add_argument("--start", action="store_true")
    ap.add_argument("--preflight", action="store_true")
    ap.add_argument("--stop", action="store_true")
    ap.add_argument("--status", action="store_true")
    ns = ap.parse_args(argv)
    out = {"arm": R.ARM, "arm_root": str(R.ARM_ROOT)}
    if ns.provision:
        import c4_provision
        out["provision"] = c4_provision.provision()
    if ns.start:
        out["kernel"] = R.start_kernel()
        out["bridge"] = R.start_bridge()
        out["dev"] = R.start_dev()
    if ns.preflight:
        out["preflight"] = R.preflight(require_ownership=False)
    if ns.status:
        out["status"] = {"ports": {str(p): R.port_open(p)
                                   for p in (5241, 9401, 23401, 8778, 23340)},
                         "bridge": R.bridge_health(), "kernel": R.kernel_health()}
    if ns.stop:
        out["cleanup"] = R.cleanup()
    print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
