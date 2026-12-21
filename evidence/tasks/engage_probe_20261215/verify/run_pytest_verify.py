# -*- coding: utf-8 -*-
"""Independent V-B pytest runner (streams output; adapter enforces wall/resources)."""
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = r"D:\eureka_agent"
files = sys.argv[1:]
if not files:
    raise SystemExit("no test files given")
cmd = [sys.executable, "-m", "pytest", *files, "-q"]
print(">>>", " ".join(cmd), flush=True)
flags = 0x08000000 if os.name == "nt" else 0
proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        text=True, encoding="utf-8", errors="replace", creationflags=flags)
assert proc.stdout is not None
for line in proc.stdout:
    print(line, end="", flush=True)
rc = proc.wait(timeout=20)
print(f"\nPYTEST_EXIT_CODE={rc}", flush=True)
sys.exit(rc)
