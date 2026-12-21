# -*- coding: utf-8 -*-
"""F17 R5 B2+B3：测试运行器（pnpm exec 形态；project 与过滤串可传）。

用法：python run_pnpm.py <logname> <project> <vitest 过滤串...>
例：python run_pnpm.py x.log renderer loadAgentSessionMessages.threeValue
"""
import io
import os
import subprocess
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

CHERRY = Path(r"d:\eureka_agent\cherry-studio-v1.9")
OUT = Path(r"d:\eureka_agent\test_reports\f17_r5")
NODE_DIR = r"C:\Program Files\nodejs"
PNPM = r"C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd"

logname = sys.argv[1]
project = sys.argv[2]
filters = sys.argv[3:]

env = dict(os.environ)
env["PATH"] = NODE_DIR + os.pathsep + env.get("PATH", "")

cmd = [PNPM, "exec", "vitest", "run", "--project", project] + filters
print("[run]", " ".join(cmd), flush=True)
r = subprocess.run(cmd, cwd=str(CHERRY), env=env, capture_output=True, text=True,
                   encoding="utf-8", errors="replace", shell=True, timeout=30 * 60)
OUT.mkdir(parents=True, exist_ok=True)
log = OUT / logname
log.write_text(
    f"$ {' '.join(cmd)}\n(exit={r.returncode})\n\n--- STDOUT ---\n{r.stdout}\n--- STDERR ---\n{r.stderr}\n",
    encoding="utf-8",
)
print(f"[exit={r.returncode}] log -> {log}")
sys.exit(0 if r.returncode == 0 else 1)
