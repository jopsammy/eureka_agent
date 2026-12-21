# -*- coding: utf-8 -*-
"""T9-M vitest main 全量回归 runner（python -> pnpm.cmd exec vitest，规避 Out-File）。"""
import os
import re
import subprocess
import time
from shutil import which

ROOT = r"d:\eureka_agent\cherry-studio-v1.9"
OUT = r"d:\eureka_agent\test_reports\f13_t9m_reg_main.txt"

t0 = time.time()
p = subprocess.run(
    [which("pnpm.cmd"), "exec", "vitest", "run", "--project", "main"],
    cwd=ROOT,
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace",
)
dt = time.time() - t0
out = p.stdout or ""
err = p.stderr or ""
m_pass = re.findall(r"Tests\s+(\d+) passed", out)
m_fail = re.findall(r"(\d+) failed", out)
m_skip = re.findall(r"(\d+) skipped", out)
with open(OUT, "w", encoding="utf-8") as fh:
    fh.write(f"# T9-M vitest main full regression @ {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    fh.write(f"cmd: pnpm exec vitest run --project main\n")
    fh.write(f"exit: {p.returncode}\nelapsed: {dt:.1f}s\n\n")
    fh.write(out)
    if not out.endswith("\n"):
        fh.write("\n")
    fh.write("\n--- stderr tail ---\n")
    fh.write(err[-4000:])
print(f"exit={p.returncode} elapsed={dt:.1f}s passed_groups={m_pass} failed={m_fail} skipped={m_skip}")
print(f"evidence: {OUT}")
