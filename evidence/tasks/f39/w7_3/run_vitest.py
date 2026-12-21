# -*- coding: utf-8 -*-
"""W7-3 wrapper: invoke vitest via node.exe (no pnpm layer) for F40 adapter."""
from __future__ import annotations

import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
VITEST = os.path.join(CHERRY, "node_modules", "vitest", "vitest.mjs")
cmd = ["node", VITEST] + sys.argv[1:]
print(">>>", " ".join(cmd), flush=True)
proc = subprocess.run(
    cmd,
    cwd=CHERRY,
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace",
    creationflags=0x08000000,
    timeout=110,
)
out = (proc.stdout or "") + (proc.stderr or "")
print("\n".join(out.splitlines()[-80:]))
print("EXIT_CODE =", proc.returncode)
raise SystemExit(proc.returncode)
