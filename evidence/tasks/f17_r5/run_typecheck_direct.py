# -*- coding: utf-8 -*-
"""直接 node tsgo.js 形态（对齐 f21 fix_k1 基线调用）。"""
import io
import os
import subprocess
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

CHERRY = r"d:\eureka_agent\cherry-studio-v1.9"
NODE = r"C:\Program Files\nodejs\node.exe"
TSGO = r"node_modules\@typescript\native-preview\bin\tsgo.js"
OUT = r"D:\eureka_agent\test_reports\f17_r5\typecheck_web_direct_b3.log"

env = dict(os.environ)
env["PATH"] = r"C:\Program Files\nodejs" + os.pathsep + env.get("PATH", "")
cmd = [NODE, TSGO, "--noEmit", "-p", "tsconfig.web.json", "--composite", "false"]
r = subprocess.run(cmd, cwd=CHERRY, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
with open(OUT, "w", encoding="utf-8") as fh:
    fh.write("$ " + " ".join(cmd) + f"\nexit={r.returncode}\n\n--- STDOUT ---\n{r.stdout}\n--- STDERR ---\n{r.stderr}\n")
print("exit=", r.returncode, "log ->", OUT)
