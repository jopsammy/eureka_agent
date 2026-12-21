# -*- coding: utf-8 -*-
"""Run the tsx corpus comparison (JS provider vs Rust-generated rust_widths.json)."""
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
TSX = os.path.join(CHERRY, "node_modules", ".bin", "tsx.cmd")
EVIDENCE_DIR = r"D:\eureka_agent\test_reports\tui_render_order_20261218\evidence_X"
SCRIPT = os.path.join(EVIDENCE_DIR, "compare_corpus.mts")
LOG = os.path.join(EVIDENCE_DIR, "compare_corpus.log")

cmd = [TSX, SCRIPT]
print(">>>", " ".join(cmd), flush=True)
try:
    proc = subprocess.run(
        cmd,
        cwd=CHERRY,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        shell=False,
        creationflags=(0x08000000 if os.name == "nt" else 0),
    )
    rc = proc.returncode
    out = (proc.stdout or "") + (proc.stderr or "")
except subprocess.TimeoutExpired as exc:
    rc = 124
    out = (exc.stdout or "") + "\n[TIMEOUT 120s]\n" + (exc.stderr or "")

with open(LOG, "w", encoding="utf-8") as f:
    f.write(out)
print(out)
print("LOG_PATH =", LOG)
print("EXIT_CODE =", rc)
sys.exit(rc)
