"""Run independent Node live verification for opencode-go x-opencode-session header.

Usage: python run_live_aiCore.py <abs_out_json_path>
Guards: avail >= 6144MB, node subprocess timeout 60s, key never printed/redacted.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

import psutil

HERE = os.path.dirname(os.path.abspath(__file__))
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
MJS = os.path.join(HERE, "verify_live_aiCore.mjs")
AUTH = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "auth.json")
TIMEOUT_S = 60


def main() -> int:
    out_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "live_aiCore_result.json")
    avail = psutil.virtual_memory().available / 1024 / 1024
    if avail < 6144:
        print(json.dumps({"overall": "BLOCKED", "reason": f"avail {avail:.1f}MB < 6144MB"}))
        return 2
    node = NODE if os.path.exists(NODE) else "node.exe"
    t0 = time.time()
    try:
        proc = subprocess.run(
            [node, MJS],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT_S,
            creationflags=0x08000000,
        )
        rc = proc.returncode
        stdout, stderr = proc.stdout, proc.stderr
        timed_out = False
    except subprocess.TimeoutExpired as exc:
        rc = -9
        stdout = exc.stdout if isinstance(exc.stdout, str) else ""
        stderr = (exc.stderr if isinstance(exc.stderr, str) else "") + f"\nTIMEOUT after {TIMEOUT_S}s\n"
        timed_out = True
    elapsed = time.time() - t0

    try:
        auth = json.load(open(AUTH, encoding="utf-8"))
        secret = auth.get("opencode-go", {}).get("key", "")
    except Exception:
        secret = ""
    if secret:
        stdout = stdout.replace(secret, "***REDACTED***")
        stderr = stderr.replace(secret, "***REDACTED***")

    payload = {
        "rc": rc,
        "timed_out": timed_out,
        "elapsed_s": round(elapsed, 2),
        "avail_before_mb": round(avail, 1),
        "stdout": stdout.strip(),
        "stderr": stderr.strip()[:2000],
    }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(json.dumps({"rc": rc, "timed_out": timed_out, "elapsed_s": payload["elapsed_s"], "out": out_path}))
    return rc


if __name__ == "__main__":
    sys.exit(main())
