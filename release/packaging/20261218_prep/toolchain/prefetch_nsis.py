import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

OUT = Path(r"D:\eureka_agent\test_reports\packaging_prep_20261218\toolchain")
CWD = r"D:\eureka_agent\cherry-studio-v1.9"
NODE = shutil.which("node") or r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
JS = str(OUT / "prefetch_nsis.js")

results = []
for key, timeout_s in [("nsis", 115), ("nsis-resources", 115)]:
    log_path = OUT / f"prefetch_{key.replace('-', '_')}.log"
    started = time.time()
    record = {"key": key, "timeout_s": timeout_s, "log": str(log_path)}
    try:
        proc = subprocess.run(
            [NODE, JS, key],
            cwd=CWD,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
        )
        record["rc"] = proc.returncode
        record["stdout"] = proc.stdout
        record["stderr"] = proc.stderr
        log_path.write_text(
            f"$ node {JS} {key}\n# cwd={CWD}\n# rc={proc.returncode}\n--- stdout ---\n{proc.stdout}\n--- stderr ---\n{proc.stderr}\n",
            encoding="utf-8",
        )
    except subprocess.TimeoutExpired as e:
        record["rc"] = "TIMEOUT"
        record["stdout"] = (e.stdout or "") if isinstance(e.stdout, str) else ""
        record["stderr"] = (e.stderr or "") if isinstance(e.stderr, str) else ""
        log_path.write_text(
            f"# TIMEOUT after {timeout_s}s: node {JS} {key}\n--- stdout ---\n{record['stdout']}\n--- stderr ---\n{record['stderr']}\n",
            encoding="utf-8",
        )
    record["elapsed_s"] = round(time.time() - started, 2)
    results.append(record)
    print(json.dumps({k: record[k] for k in ("key", "rc", "elapsed_s")}, ensure_ascii=False))

(OUT / "prefetch_nsis_result.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
