# -*- coding: utf-8 -*-
"""f28 W5 live leaf: launch dev instance offset 45 (vite 5218 / cdp 9378 / api 23378).

Non-blocking, no visible window. Shared kernel 4096 / shared bridge 8770 are attach-only
and never restarted. This instance runs the CURRENT renderer source (includes W4-M2 Q5).
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"d:\eureka_agent")
OUT = Path(__file__).resolve().parent
LOG = OUT / "dev45_launcher_stdout.log"

env = os.environ.copy()
env["EUREKA_SPECTRUM_OFFSET"] = "45"
env["PYTHONPATH"] = str(ROOT / "modules")
env["PYTHONUTF8"] = "0"

cmd = [sys.executable, str(ROOT / "start_dev.py"), "--no-kill", "--require-kernel"]
creationflags = 0x08000000 if os.name == "nt" else 0
f = open(LOG, "w", encoding="utf-8", errors="replace")
proc = subprocess.Popen(
    cmd, cwd=str(ROOT), env=env, stdout=f, stderr=subprocess.STDOUT, creationflags=creationflags
)
(OUT / "dev45_launcher_pid.json").write_text(
    json.dumps({"pid": proc.pid, "cmd": cmd, "offset": 45,
                "started_at": time.strftime("%Y-%m-%dT%H:%M:%S")},
               ensure_ascii=False, indent=2),
    encoding="utf-8",
)
print("launcher_pid", proc.pid)
