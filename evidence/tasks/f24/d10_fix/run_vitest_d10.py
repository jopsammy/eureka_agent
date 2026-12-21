# -*- coding: utf-8 -*-
"""F05-D10 channel-A TypeScript runner (invoked through F40 adapter).

Runs the D10 settled-reconcile test plus the two same-surface regression files
(delegationBackfill / timing) through `pnpm.cmd exec vitest run --project main`.
vitest assertions are the oracle; this runner only launches + records + emits
PROGRESS heartbeats.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
CHERRY = os.path.join(ROOT, "cherry-studio-v1.9")
NODE = os.path.join(ROOT, ".nodejs", "node.exe")
if not os.path.exists(NODE):
    NODE = "node"
VITEST_MJS = os.path.join(CHERRY, "node_modules", "vitest", "vitest.mjs")
BASE = "src/main/services/agents/services/__tests__"
FILES = [
    BASE + "/EurekaAgentService.d10SettledReconcile.test.ts",
    BASE + "/EurekaAgentService.delegationBackfill.test.ts",
    BASE + "/EurekaAgentService.timing.test.ts",
]
LOG_DIR = os.path.join(ROOT, "test_reports", "f24", "d10_fix")
OUT = os.path.join(LOG_DIR, "channelA_vitest_d10.log")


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
    progress({"phase": "start", "files": FILES})
    t0 = time.time()
    # Direct node invocation (avoid pnpm.cmd/cmd.exe wrapper process tree → lower RSS).
    # Single fork keeps the transform worker footprint bounded (heavy-runner discipline).
    cmd = [NODE, VITEST_MJS, "run", "--project", "main",
           "--pool=forks", "--poolOptions.forks.singleFork=true",
           "--no-file-parallelism", *FILES]
    proc = subprocess.run(
        cmd, cwd=CHERRY, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=110,
        creationflags=0x08000000,
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    os.makedirs(LOG_DIR, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("$ %s\n" % " ".join(cmd))
        fh.write("cwd: %s\nexit_code: %d\nelapsed_s: %.3f\n---\n" % (CHERRY, proc.returncode, time.time() - t0))
        fh.write(out)
    summary = [ln for ln in out.splitlines() if ("Test Files" in ln or "Tests " in ln or "FAIL " in ln)]
    print("\n".join(summary[-10:]))
    progress({"phase": "done", "exit": proc.returncode, "elapsed_s": round(time.time() - t0, 3)})
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
