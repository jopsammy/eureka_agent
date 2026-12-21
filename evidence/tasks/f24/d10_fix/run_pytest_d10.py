# -*- coding: utf-8 -*-
"""F05-D10 channel-A Python runner (invoked through F40 adapter).

Runs the module0 governance-consumer pytest (includes the F05-D10 sync-publish
tests + full-file regression) and exits with pytest's status.  Emits PROGRESS
heartbeats for the F40 adapter (stdout/stderr are redirected to files by the
adapter; TEST_WALL_PROGRESS_FILE provides an explicit heartbeat channel).

This runner does not own the oracle: pytest assertions are the oracle.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
TEST_FILE = os.path.join(ROOT, "modules", "模块0_核适配层", "test_u0_governance_consumer.py")
LOG_DIR = os.path.join(ROOT, "test_reports", "f24", "d10_fix")
OUT = os.path.join(LOG_DIR, "channelA_pytest_u0_governance_consumer.log")


def progress(obj: dict) -> None:
    line = "PROGRESS " + json.dumps(obj, ensure_ascii=False)
    print(line, flush=True)
    pf = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if pf:
        try:
            with open(pf, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except Exception:  # noqa: BLE001
            pass


def main() -> int:
    progress({"phase": "start", "test": TEST_FILE})
    t0 = time.time()
    cmd = [sys.executable, "-m", "pytest", TEST_FILE, "-q"]
    proc = subprocess.run(
        cmd, cwd=ROOT, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=110,
        creationflags=0x08000000,
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    os.makedirs(LOG_DIR, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("$ %s\n" % " ".join(cmd))
        fh.write("exit_code: %d\nelapsed_s: %.3f\n---\n" % (proc.returncode, time.time() - t0))
        fh.write(out)
    tail = "\n".join(out.strip().splitlines()[-8:])
    print(tail)
    progress({"phase": "done", "exit": proc.returncode, "elapsed_s": round(time.time() - t0, 3)})
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
