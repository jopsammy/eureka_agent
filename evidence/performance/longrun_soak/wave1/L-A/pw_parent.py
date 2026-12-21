# -*- coding: utf-8 -*-
"""Parent-watchdog test parent: spawns pw_baby(--parent-pid <own pid>) then idles.

The orchestrator kills ONLY this process (no tree kill) to prove the baby's real
parent-pid watchdog self-exits (no orphan) instead of relying on tree kill.
Writes its own pid to --marker-file.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time

_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def main() -> int:
    ap = argparse.ArgumentParser(prog="pw_parent")
    ap.add_argument("--baby-marker", required=True)
    ap.add_argument("--log", default="")
    ap.add_argument("--own-marker", required=True)
    args = ap.parse_args()

    here = os.path.dirname(os.path.abspath(__file__))
    baby = os.path.join(here, "pw_baby.py")
    env = dict(os.environ)
    env["MODULE0_DIR"] = os.environ.get("MODULE0_DIR", "")
    child = subprocess.Popen(
        [sys.executable, baby, "--parent-pid", str(os.getpid()),
         "--marker-file", args.baby_marker, "--log", args.log],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, creationflags=_NO_WINDOW, env=env)
    with open(args.own_marker, "w", encoding="utf-8") as fh:
        fh.write("%d\n%d" % (os.getpid(), child.pid))
    if args.log:
        try:
            with open(args.log, "a", encoding="utf-8") as fh:
                fh.write("parent_up pid=%d baby=%d\n" % (os.getpid(), child.pid))
        except OSError:
            pass
    while True:
        time.sleep(1.0)


if __name__ == "__main__":
    sys.exit(main())
