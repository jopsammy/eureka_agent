# -*- coding: utf-8 -*-
"""F17 R5 B2+B3：typecheck 运行器（pnpm exec tsgo；node/web 双跑）。

用法：python run_typecheck.py <node|web> <logname>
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

which = sys.argv[1]
logname = sys.argv[2]
project = f"tsconfig.{which}.json"

env = dict(os.environ)
env["PATH"] = NODE_DIR + os.pathsep + env.get("PATH", "")

cmd = [PNPM, "exec", "tsgo", "--noEmit", "-p", project, "--composite", "false"]
print("[run]", " ".join(cmd), flush=True)
r = subprocess.run(cmd, cwd=str(CHERRY), env=env, capture_output=True, text=True,
                   encoding="utf-8", errors="replace", shell=True, timeout=30 * 60)
log = OUT / logname
log.write_text(f"$ {' '.join(cmd)}\n(exit={r.returncode})\n\n--- STDOUT ---\n{r.stdout}\n--- STDERR ---\n{r.stderr}\n",
               encoding="utf-8")
print(f"[exit={r.returncode}] log -> {log}")
sys.exit(0 if r.returncode == 0 else 1)
