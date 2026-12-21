# -*- coding: utf-8 -*-
"""Clean restart of the R17-RERUN-V3 dev-70 stack, via the campaign's recorded launchers.

Order is forced by launch_dev70_r17.py's own preflight (it hard-requires the
dedicated bridge and isolated kernel to be healthy before spawning start_dev):
  kernel_launcher_r17.py --arm clean
  run_r17.py --arm clean --start-bridge
  launch_dev70_r17.py --arm clean
No source is modified; only recorded entry points are invoked.
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(r"D:\eureka_agent")
ENV = ROOT / "test_reports" / "r17_rerun_v3_20261122" / "env"
SUMMARY = ENV / "11e_start_steps.json"
HERE = ROOT / "test_reports" / "r17" / "_harness"

BASE_ENV = {
    "R17_OFFSET": "70",
    "R17_INSTANCE_TAG": "dev-70",
    "R17_VITE_PORT": "5243",
    "R17_CDP_PORT": "9403",
    "R17_API_PORT": "23403",
    "R17_BRIDGE_PORT": "8781",
    "R17_KERNEL_PORT": "23342",
    "PYTHONIOENCODING": "utf-8",
}

STEPS = [
    ("kernel", [sys.executable, str(HERE / "kernel_launcher_r17.py"), "--arm", "clean"],
     "11b_kernel.txt", 360),
    ("bridge", [sys.executable, str(HERE / "run_r17.py"), "--arm", "clean", "--start-bridge"],
     "11c_bridge.txt", 360),
    ("launch", [sys.executable, str(HERE / "launch_dev70_r17.py"), "--arm", "clean"],
     "11d_launch.txt", 360),
]


def main():
    env = dict(os.environ)
    env.update(BASE_ENV)
    results = []
    for name, argv, out_name, timeout in STEPS:
        t0 = time.monotonic()
        try:
            p = subprocess.run(argv, cwd=str(ROOT), env=env, capture_output=True,
                               timeout=timeout)
            rc = p.returncode
            stdout = (p.stdout or b"").decode("utf-8", "replace")
            stderr = (p.stderr or b"").decode("utf-8", "replace")
        except subprocess.TimeoutExpired as exc:
            rc = "TIMEOUT"
            stdout = (exc.stdout or b"").decode("utf-8", "replace") if exc.stdout else ""
            stderr = (exc.stderr or b"").decode("utf-8", "replace") if exc.stderr else ""
        (ENV / out_name).write_text(
            "argv=%s\nrc=%s\n---stdout---\n%s\n---stderr---\n%s\n"
            % (json.dumps(argv, ensure_ascii=False), rc, stdout, stderr), encoding="utf-8")
        results.append({"step": name, "rc": rc, "capture": str(ENV / out_name),
                        "elapsed_s": round(time.monotonic() - t0, 1)})
        if rc != 0:
            break
    gate = None
    gp = ROOT / "test_reports/r17/arms/clean/gate/launch_dev70_70.json"
    if gp.is_file():
        try:
            gate = json.loads(gp.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            gate = None
    payload = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "steps": results,
               "launch_gate": None if gate is None else {
                   k: gate.get(k) for k in ("value", "verdict", "reason", "reason_class",
                                            "start_dev_pid", "dev_pid", "dev_alive",
                                            "instance_port_owners", "post_ports",
                                            "avail_mb_after_wait", "related_pids", "ts")}}
    SUMMARY.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"out": str(SUMMARY), "steps": [(r["step"], r["rc"]) for r in results],
                      "launch_gate": payload["launch_gate"]}, ensure_ascii=False)[:1200])


if __name__ == "__main__":
    main()
