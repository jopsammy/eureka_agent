# -*- coding: utf-8 -*-
"""F17 R5 B1：主进程单测运行器（经 Python subprocess 调 node.exe，§4.9/AGENTS.md 工具链约束）。

用法：
  python run_unit.py <logname> [vitest 过滤串...]

例：
  python run_unit.py red_unit_run.log src/main/services/agents/services/__tests__/SessionMessageService.terminalSynthesis.test.ts
"""
import os
import subprocess
import sys
from pathlib import Path

CHERRY = Path(r"d:\eureka_agent\cherry-studio-v1.9")
OUT = Path(r"d:\eureka_agent\test_reports\f17_r5")
NODE_DIR = r"C:\Program Files\nodejs"
NODE = os.path.join(NODE_DIR, "node.exe")
NPM_CLI = os.path.join(NODE_DIR, "node_modules", "npm", "bin", "npm-cli.js")

logname = sys.argv[1] if len(sys.argv) > 1 else "unit_run.log"
filters = sys.argv[2:] or ["src/main/services/agents/services/__tests__/SessionMessageService.terminalSynthesis.test.ts"]

env = dict(os.environ)
env["PATH"] = NODE_DIR + os.pathsep + env.get("PATH", "")

cmd = [NODE, NPM_CLI, "run", "test:main", "--"] + filters
print("[run]", " ".join(cmd), flush=True)
r = subprocess.run(cmd, cwd=str(CHERRY), env=env, capture_output=True, text=True,
                   encoding="utf-8", errors="replace", timeout=30 * 60)
OUT.mkdir(parents=True, exist_ok=True)
log = OUT / logname
log.write_text(
    f"$ {' '.join(cmd)}\n(exit={r.returncode})\n\n--- STDOUT ---\n{r.stdout}\n--- STDERR ---\n{r.stderr}\n",
    encoding="utf-8",
)
print(f"[exit={r.returncode}] log -> {log}")
print((r.stdout or "")[-3000:])
print((r.stderr or "")[-1500:])
sys.exit(0 if r.returncode == 0 else 1)
