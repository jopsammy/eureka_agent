# -*- coding: utf-8 -*-
"""Affected-test runner for f31 H1-H5 deletion batch (invoked via F40 test_entry_adapter).

Runs vitest `renderer` project for the two static tests that reference the deleted objects:
  - src/renderer/src/components/Eureka/__tests__/madokaStatic.test.ts
  - src/renderer/src/pages/home/Inputbar/tools/__tests__/permissionModeTool.tier.test.ts
Code-level wall: subprocess.run(timeout=) + monotonic; heartbeat via TEST_WALL_PROGRESS_FILE.
"""
import io
import json
import os
import subprocess
import sys
import time

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
CNW = 0x08000000
WALL = 110
FILES = [
    "src/renderer/src/components/Eureka/__tests__/madokaStatic.test.ts",
    "src/renderer/src/pages/home/Inputbar/tools/__tests__/permissionModeTool.tier.test.ts",
]


def heartbeat(msg):
    line = json.dumps({"t": round(time.monotonic(), 3), "msg": msg}, ensure_ascii=False)
    print("PROGRESS " + line, flush=True)
    p = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if p:
        try:
            with io.open(p, "a", encoding="utf-8") as f:
                f.write("PROGRESS " + line + "\n")
        except Exception:
            pass


def main():
    cmd = ["pnpm.cmd", "exec", "vitest", "run", "--project", "renderer"] + FILES
    heartbeat("spawn vitest renderer x2 files")
    t0 = time.monotonic()
    try:
        proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=WALL,
                              creationflags=CNW if os.name == "nt" else 0)
    except subprocess.TimeoutExpired as e:
        heartbeat("TIMEOUT")
        print("WALL_EXCEEDED", WALL)
        print((e.stdout or "")[-3000:] if isinstance(e.stdout, str) else "")
        return 1
    wall = round(time.monotonic() - t0, 3)
    heartbeat("vitest exited %s in %ss" % (proc.returncode, wall))
    tail = (proc.stdout or "")[-6000:]
    print(tail)
    print("VITEST_EXIT =", proc.returncode)
    print("WALL_ACTUAL_S =", wall)
    if proc.stderr:
        print("--- stderr tail ---")
        print(proc.stderr[-3000:])
    return 0 if proc.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
