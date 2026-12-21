# -*- coding: utf-8 -*-
"""Run the verifier's independent forest vitest via module12's vitest (node.exe
through python subprocess), capturing output. No window."""
from __future__ import annotations

import os
import subprocess

REPO = r"D:\eureka_agent"
NODE = r"C:\Program Files\nodejs\node.exe"
# fall back to resolving node from PATH via shutil
import shutil
if not os.path.exists(NODE):
    NODE = shutil.which("node") or "node"
VITEST = os.path.join(REPO, "modules", "模块12_集群树可视化", "node_modules", "vitest", "vitest.mjs")
CONFIG = os.path.join(REPO, "test_reports", "longrun_soak", "verify", "vitest.forest.verify.mjs")
LOG = os.path.join(REPO, "test_reports", "longrun_soak", "verify", "samples", "vitest_forest_verify.log")

flags = 0x08000000 if os.name == "nt" else 0
env = dict(os.environ)
env.setdefault("CI", "1")
p = subprocess.run(
    [NODE, VITEST, "run", "--config", CONFIG],
    cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace",
    timeout=180, creationflags=flags, env=env,
)
out = (p.stdout or "") + (p.stderr or "")
with open(LOG, "w", encoding="utf-8") as fh:
    fh.write(out)
print(out)
print("RC=", p.returncode)
raise SystemExit(p.returncode)
