# -*- coding: utf-8 -*-
"""Run node scripts/packaging-preflight.js with clean env (no EUREKA_*/PYTHON*)."""
import os
import shutil
import subprocess
import sys
import time

CH = r"D:\eureka_agent\cherry-studio-v1.9"
BUILD = r"D:\eureka_agent\test_reports\release_1_0_0_d\build"
out_name = sys.argv[1] if len(sys.argv) > 1 else "preflight_before.txt"
out_path = os.path.join(BUILD, out_name)

node = shutil.which("node") or r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.EXE"
env = os.environ.copy()
for k in [
    "EUREKA_SPECTRUM_OFFSET",
    "EUREKA_SKIP_RUNTIME_STAGE",
    "EUREKA_INSTANCE_TAG",
    "PYTHONPATH",
    "PYTHONHOME",
]:
    env.pop(k, None)

t0 = time.time()
try:
    cp = subprocess.run(
        [node, "scripts/packaging-preflight.js"],
        cwd=CH,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        creationflags=0x08000000,
    )
    elapsed = time.time() - t0
    combined = cp.stdout + ("\n--- STDERR ---\n" + cp.stderr if cp.stderr else "")
    header = (
        f"# preflight run: {out_name}\n# command: node scripts/packaging-preflight.js\n"
        f"# cwd: {CH}\n# rc: {cp.returncode}\n# elapsed: {elapsed:.2f}s\n# node: {node}\n\n"
    )
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(header + combined)
    lines = combined.splitlines()
    print(header)
    fails = [l for l in lines if "[FAIL]" in l or "[WARN]" in l]
    if fails:
        print("FAIL/WARN lines:")
        print("\n".join(fails))
    print("\n".join(lines[-8:]))
    print("WROTE", out_path)
    sys.exit(0 if cp.returncode == 0 else 1)
except subprocess.TimeoutExpired:
    elapsed = time.time() - t0
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(f"# TIMEOUT after {elapsed:.2f}s\n")
    print("TIMEOUT", elapsed)
    sys.exit(2)
