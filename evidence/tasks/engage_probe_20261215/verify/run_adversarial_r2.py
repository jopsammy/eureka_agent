# -*- coding: utf-8 -*-
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

CWD = r"D:\eureka_agent\cherry-studio-v1.9"
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.EXE"
TSX_CLI = os.path.join(CWD, "node_modules", "tsx", "dist", "cli.mjs")
SCRIPT = r"D:\eureka_agent\test_reports\engage_probe_20261215\verify\verify_probe_adversarial_r2.ts"
cmd = [NODE, TSX_CLI, SCRIPT]
print(">>>", " ".join(cmd), flush=True)
flags = 0x08000000 if os.name == "nt" else 0
proc = subprocess.Popen(cmd, cwd=CWD, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        text=True, encoding="utf-8", errors="replace", creationflags=flags)
assert proc.stdout is not None
for line in proc.stdout:
    print(line, end="", flush=True)
rc = proc.wait(timeout=20)
print(f"\nADVERSARIAL_R2_EXIT_CODE={rc}", flush=True)
sys.exit(rc)
