# -*- coding: utf-8 -*-
"""C4 wrapper around the N2 isolated kernel launcher (port 23340).

New file. The N2 launcher (kernel_launcher_r165.py) is imported but NOT modified; its
arm globals are re-pointed to `arms/C4` before dispatching start/status/stop.
Run_r165 passes `--arm C4`; the N2 parser would fall back to "clean", so we override.
"""
from __future__ import annotations

import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import kernel_launcher_r165 as K  # noqa: E402

R165 = pathlib.Path(r"D:\eureka_agent") / "test_reports" / "r16_5"
K.ARM = "C4"
K.ARM_ROOT = R165 / "arms" / "C4"
K.DATA = K.ARM_ROOT / "kernel-data"
K.LOGDIR = K.DATA / "logs"
K.CFG = K.DATA / "kernel_config.json"
K.DB = K.DATA / "truth_eureka.db"
K.LOG = K.LOGDIR / "kernel_r155f.log"
K.SIDECAR = K.LOGDIR / "kernel_r155f.json"
K.PIDFILE = K.DATA / "kernel_pid.json"
K.LAUNCH_JSON = K.ARM_ROOT / "gate" / "kernel_launch.json"

if __name__ == "__main__":
    raise SystemExit(K.main())
