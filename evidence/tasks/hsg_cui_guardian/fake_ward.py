# -*- coding: utf-8 -*-
"""smoke 用 fake ward：睡到父守护消失（parent-pid 看门狗兜底）。"""
from __future__ import annotations

import argparse
import os
import sys
import time

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_MODULES = os.path.join(_ROOT, "modules")
if _MODULES not in sys.path:
    sys.path.insert(0, _MODULES)

from 模块0_核适配层.u0_parent_watchdog import start_parent_watchdog  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--parent-pid", type=int, default=0)
    args = parser.parse_args()
    start_parent_watchdog(args.parent_pid, interval_s=0.5)
    print("ward pid=%d parent=%d" % (os.getpid(), args.parent_pid), flush=True)
    while True:
        time.sleep(0.5)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
