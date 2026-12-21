"""Independent verification-leaf vitest runner.
Node is invoked through Python subprocess (AGENTS: PowerShell -> node.exe is blocked).
Usage: python run_vitest.py <log_path> <timeout_s> -- <vitest args...>
"""
import os
import subprocess
import sys
import time

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
VITEST = os.path.join(CHERRY, "node_modules", "vitest", "vitest.mjs")

log_path = sys.argv[1]
timeout = int(sys.argv[2])
rest = [a for a in sys.argv[3:] if a != "--"]
cmd = [NODE, VITEST, "run", "--no-color", *rest]
t0 = time.time()
rc = -999
try:
    p = subprocess.run(
        cmd, cwd=CHERRY, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout,
    )
    out = p.stdout + "\n----STDERR----\n" + p.stderr
    rc = p.returncode
except subprocess.TimeoutExpired as e:
    out = (e.stdout or "") + "\n----STDERR----\n" + (e.stderr or "") + "\n[RUNNER] TIMEOUT"
    rc = -999

elapsed = round(time.time() - t0, 1)
header = "CMD: " + " ".join(cmd) + f"\nRC: {rc}\nELAPSED_S: {elapsed}\n\n"
with open(log_path, "w", encoding="utf-8") as f:
    f.write(header + out)
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
tail = out.strip().splitlines()[-40:]
print(header + "\n".join(tail))
