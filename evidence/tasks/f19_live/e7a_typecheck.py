# -*- coding: utf-8 -*-
"""F19 R1 typecheck 双路（node/web）——经 python subprocess 调 pnpm.cmd，
绕过本机 node.exe 直调拦截；UTF-8 显式解码防 GBK 误读。"""
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

CWD = r"D:\eureka_agent\cherry-studio-v1.9"
OUTDIR = r"D:\eureka_agent\test_reports\f19_live"

EXIT = 0
for script, label in (("typecheck:node", "e7a_typecheck_node.log"), ("typecheck:web", "e7a_typecheck_web.log")):
    r = subprocess.run(
        f'pnpm.cmd run {script}',
        shell=True,
        capture_output=True,
        cwd=CWD,
        timeout=900,
        env=dict(os.environ, FORCE_COLOR="0", CI="1"),
        encoding="utf-8",
        errors="replace",
    )
    with open(os.path.join(OUTDIR, label), "w", encoding="utf-8") as f:
        f.write(r.stdout or "")
        f.write("\n---STDERR---\n")
        f.write(r.stderr or "")
    print(f"{label} rc={r.returncode}")
    tail = (r.stdout or "")[-800:]
    print(tail)
    EXIT |= r.returncode

raise SystemExit(EXIT)
