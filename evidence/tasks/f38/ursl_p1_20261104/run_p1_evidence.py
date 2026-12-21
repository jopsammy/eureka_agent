"""Run the URSL P1 channel-A suite and persist evidence (UTF-8)."""

from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys

ROOT = r"D:\eureka_agent\modules\模块14_崔判官系统"
TESTS = os.path.join(ROOT, "tests")
EVIDENCE = r"D:\eureka_agent\test_reports\f38\ursl_p1_20261104"

os.makedirs(EVIDENCE, exist_ok=True)
env = dict(os.environ)
env["URSL_P1_EVIDENCE_DIR"] = EVIDENCE
env["PYTHONIOENCODING"] = "utf-8"
env["PYTHONUTF8"] = "1"
env["PYTHONDONTWRITEBYTECODE"] = "1"

cmd = [sys.executable, "-m", "pytest", TESTS, "-q"]
started = dt.datetime.now(dt.timezone.utc).isoformat()
proc = subprocess.run(
    cmd,
    cwd=ROOT,
    env=env,
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace",
    timeout=280,
)
finished = dt.datetime.now(dt.timezone.utc).isoformat()

with open(os.path.join(EVIDENCE, "pytest_full.txt"), "w", encoding="utf-8", newline="\n") as handle:
    handle.write(f"command: {' '.join(cmd)}\n")
    handle.write(f"cwd: {ROOT}\n")
    handle.write(f"started: {started}\n")
    handle.write(f"finished: {finished}\n")
    handle.write(f"returncode: {proc.returncode}\n")
    handle.write("--- stdout ---\n")
    handle.write(proc.stdout)
    handle.write("\n--- stderr ---\n")
    handle.write(proc.stderr)

evidence_files = sorted(
    name for name in os.listdir(EVIDENCE) if name.endswith(".json")
)
meta = {
    "command": cmd,
    "cwd": ROOT,
    "started": started,
    "finished": finished,
    "returncode": proc.returncode,
    "python": sys.version,
    "evidence_files": evidence_files,
    "pytest_summary": proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else "",
}
with open(os.path.join(EVIDENCE, "run_meta.json"), "w", encoding="utf-8", newline="\n") as handle:
    json.dump(meta, handle, ensure_ascii=False, indent=2, sort_keys=True)
    handle.write("\n")

print(json.dumps(meta, ensure_ascii=False, indent=2))
sys.exit(proc.returncode)
