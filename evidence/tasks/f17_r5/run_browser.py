# -*- coding: utf-8 -*-
"""F17 R5 B2+B3：浏览器套件运行器（经 Python subprocess 调 node.exe，AGENTS.md 工具链约束）。

用法：
  python run_browser.py <logname> <vitest 过滤串...>
（vitest --project renderer-browser；真实 Chromium headless）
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
NODE = os.path.join(NODE_DIR, "node.exe")
NPM_CLI = os.path.join(NODE_DIR, "node_modules", "npm", "bin", "npm-cli.js")

logname = sys.argv[1] if len(sys.argv) > 1 else "browser_run.log"
filters = sys.argv[2:] or ["AgentSessionMessages.f19e4", "AgentSessionMessages.f19e5"]

env = dict(os.environ)
env["PATH"] = NODE_DIR + os.pathsep + env.get("PATH", "")

cmd = [NODE, NPM_CLI, "test", "--", "--project", "renderer-browser"] + filters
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
print((r.stdout or "")[-4000:])
sys.exit(0 if r.returncode == 0 else 1)
