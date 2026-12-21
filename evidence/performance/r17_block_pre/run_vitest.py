# -*- coding: utf-8 -*-
"""R17-BLOCK-PRE: run a renderer-browser vitest file from the cherry project root.

The F40 adapter spawns with the caller's cwd; vitest's config uses project-relative
paths (`packages/aiCore/vitest.config.ts`), so the run must start in cherry-studio-v1.9.
This wrapper only chdirs + execs node vitest (no product/test modification).

Usage (through the adapter):
  --script python --script-arg test_reports/r17_block_pre/run_vitest.py \
  --script-arg <test-file-abs-or-relative-to-cherry> [--script-arg ...more vitest args]
"""
from __future__ import annotations

import os
import subprocess
import sys

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
VITEST = os.path.join(CHERRY, "node_modules", "vitest", "vitest.mjs")


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print("usage: run_vitest.py <test-file> [vitest args...]", file=sys.stderr)
        return 2
    argv = [NODE, VITEST, "run", "--project", "renderer-browser"] + args
    print("SPAWN cwd=%s argv=%s" % (CHERRY, argv), flush=True)
    env = dict(os.environ)
    # Keep the project's own node on PATH for transitive tooling.
    return subprocess.call(argv, cwd=CHERRY, env=env)


if __name__ == "__main__":
    raise SystemExit(main())
