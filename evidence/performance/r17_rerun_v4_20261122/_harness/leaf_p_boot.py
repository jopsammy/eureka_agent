# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf P -- dev-70 own-stack bring-up (controlled, own PID tree only).

Same audited restart path as `stack_boot_v4.py`, but bound to a leaf-P run-scoped batch dir
(`runs/LEAF_P_BOOT`) so no prior run's evidence is overwritten. Never touches shared kernel
23336 / bridge 8770 / Cherry 23333 / dev-77.

Env (per the R17 brief):
  EUREKA_LEASE_TTL_MS=180000
  EUREKA_EXEC_CONFIG / EUREKA_KERNEL_CONFIG_PATH = <abs kernel_config_70.json>
  EUREKA_KERNEL_WRITE_LAG_MS_MAX=120000
  TASK_MAX_DEPTH=3 / MAX_TOOL_ROUNDS=12 / MAX_MODEL_CALLS=16

CLI: python leaf_p_boot.py [--verify]
"""
from __future__ import annotations

import json
import os
import sys
import time

ROOT = r"D:\eureka_agent"
HARNESS = os.path.dirname(os.path.abspath(__file__))
if HARNESS not in sys.path:
    sys.path.insert(0, HARNESS)

CFG70 = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                     "kernel-data-70", "kernel_config_70.json")
OUT_ROOT = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122", "runs", "LEAF_P_BOOT")
SEG = os.path.join(OUT_ROOT, "seg-boot")

BOOT_ENV = {
    "EUREKA_LEASE_TTL_MS": "180000",
    "EUREKA_EXEC_CONFIG": CFG70,
    "EUREKA_KERNEL_CONFIG_PATH": CFG70,
    "EUREKA_KERNEL_WRITE_LAG_MS_MAX": "120000",
    "TASK_MAX_DEPTH": "3",
    "MAX_TOOL_ROUNDS": "12",
    "MAX_MODEL_CALLS": "16",
}


def main() -> int:
    verify_only = "--verify" in sys.argv[1:]
    os.makedirs(OUT_ROOT, exist_ok=True)
    for k, v in BOOT_ENV.items():
        os.environ[k] = v
    report = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
              "mode": "verify" if verify_only else "boot",
              "cfg_exists": os.path.isfile(CFG70), "cfg_path": CFG70,
              "env_keys": sorted(BOOT_ENV)}

    import run_r17_root_n21_v4 as R  # noqa: E402

    R.configure_run("LEAF_P_BOOT")
    report["ports"] = R.PORTS
    if verify_only:
        ready = R.readiness()
        report["ready"] = ready
        report["ok"] = bool(ready.get("ok"))
    else:
        rec = R.restart_instance(SEG, "leaf_p_boot")
        report["restart"] = rec
        ready = R.readiness()
        report["ready"] = ready
        report["ok"] = bool(rec.get("ok") and ready.get("ok"))
        report["pids"] = rec.get("after_pids") or {}
    report["avail_mb"] = R._avail_mb()
    out = os.path.join(OUT_ROOT, "boot.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"ok": report["ok"], "pids": report.get("pids"),
                      "checks": (report.get("ready") or {}).get("checks"),
                      "avail_mb": report["avail_mb"], "out": out}, ensure_ascii=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
