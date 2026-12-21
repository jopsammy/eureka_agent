# -*- coding: utf-8 -*-
"""Run cherry-studio-v1.9 vitest renderer project for a given test path via Python subprocess.

Usage: python run_vitest.py <evidence_log_name> [test_relative_path]
Writes full output to evidence_X/<evidence_log_name> and prints a bounded tail.
"""
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
VITEST = os.path.join(CHERRY, "node_modules", ".bin", "vitest.cmd")
EVIDENCE_DIR = r"D:\eureka_agent\test_reports\tui_render_order_20261218\evidence_X"

log_name = sys.argv[1] if len(sys.argv) > 1 else "vitest.log"
test_rel = (
    sys.argv[2]
    if len(sys.argv) > 2
    else "src/renderer/src/tuiTerminal/__tests__/xtermUnicodeProvider.test.ts"
)

cmd = [
    VITEST,
    "run",
    "--project",
    "renderer",
    "--reporter=verbose",
    test_rel,
]
print(">>>", " ".join(cmd), flush=True)
try:
    proc = subprocess.run(
        cmd,
        cwd=CHERRY,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=240,
        shell=False,
        creationflags=(0x08000000 if os.name == "nt" else 0),
    )
    rc = proc.returncode
    out = (proc.stdout or "") + (proc.stderr or "")
except subprocess.TimeoutExpired as exc:
    rc = 124
    out = (exc.stdout or "") + "\n[TIMEOUT 240s]\n" + (exc.stderr or "")

log_path = os.path.join(EVIDENCE_DIR, log_name)
with open(log_path, "w", encoding="utf-8") as f:
    f.write(out)
lines = out.splitlines()
print("\n".join(lines[-80:]))
print("LOG_PATH =", log_path)
print("EXIT_CODE =", rc)
sys.exit(rc)
