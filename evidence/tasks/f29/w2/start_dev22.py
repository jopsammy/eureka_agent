#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""f29 WP2 real migration: launch one shallow-isolated dev instance at offset 22 (no window)."""

import io
import os
import subprocess
import sys

ROOT = r"d:\eureka_agent"
BASE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(BASE, "dev22_launcher_stdout.log")
PID = os.path.join(BASE, "dev22_launcher.pid")


def main():
    env = dict(os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = "22"
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    flags = 0x08000000 if os.name == "nt" else 0
    fh = io.open(LOG, "w", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        [sys.executable, os.path.join(ROOT, "start_dev.py"), "--no-kill"],
        cwd=ROOT,
        env=env,
        stdout=fh,
        stderr=subprocess.STDOUT,
        creationflags=flags,
    )
    with io.open(PID, "w", encoding="utf-8") as f:
        f.write(str(proc.pid))
    print(proc.pid)
    return 0


if __name__ == "__main__":
    sys.exit(main())
