# -*- coding: utf-8 -*-
"""smoke 用 fake CUI ward：spawn 一个带 multiprocessing 标记的孙进程，再常驻。"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_MODULES = os.path.join(_ROOT, "modules")
if _MODULES not in sys.path:
    sys.path.insert(0, _MODULES)

from 模块0_核适配层.u0_parent_watchdog import start_parent_watchdog  # noqa: E402

_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_GC_CODE = "import time  # multiprocessing spawn_main\nimport time\ntime.sleep(600)"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--parent-pid", type=int, default=0)
    parser.add_argument("--grandchild-file", required=True)
    args = parser.parse_args()
    child = subprocess.Popen(
        [sys.executable, "-c", _GC_CODE],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, creationflags=_NO_WINDOW)
    with open(args.grandchild_file, "w", encoding="utf-8") as fh:
        fh.write(str(child.pid))
    print("ward pid=%d grandchild=%d" % (os.getpid(), child.pid), flush=True)
    start_parent_watchdog(args.parent_pid, interval_s=0.5)
    while True:
        time.sleep(0.5)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
