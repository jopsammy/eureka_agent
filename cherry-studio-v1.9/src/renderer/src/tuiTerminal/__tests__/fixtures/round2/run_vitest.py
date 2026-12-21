# -*- coding: utf-8 -*-
"""Run cherry vitest renderer test and store log in round2/ via Python subprocess."""
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
VITEST = os.path.join(CHERRY, "node_modules", ".bin", "vitest.cmd")
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, sys.argv[1] if len(sys.argv) > 1 else "green_vitest.log")
TEST = "src/renderer/src/tuiTerminal/__tests__/xtermUnicodeProvider.test.ts"

cmd = [VITEST, "run", "--project", "renderer", "--reporter=verbose", TEST]
print(">>>", " ".join(cmd), flush=True)
try:
    proc = subprocess.run(
        cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=240, shell=False, creationflags=(0x08000000 if os.name == "nt" else 0),
    )
    rc = proc.returncode
    out = (proc.stdout or "") + (proc.stderr or "")
except subprocess.TimeoutExpired as exc:
    rc = 124
    out = (exc.stdout or "") + "\n[TIMEOUT 240s]\n" + (exc.stderr or "")
with open(LOG, "w", encoding="utf-8") as f:
    f.write(out)
lines = out.splitlines()
print("\n".join(lines[-40:]))
print("LOG_PATH =", LOG)
print("EXIT_CODE =", rc)
sys.exit(rc)
