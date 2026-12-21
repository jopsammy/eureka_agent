"""Read-only probe: run `python start_dev.py --self-iteration --status --json` with a controlled env.

Usage: python status_probe.py <out_json_prefix>

Writes <prefix>.json (parsed payload + metadata) and <prefix>.txt (raw stdout/stderr).
No writes are made by start_dev.py --status; this script only records evidence.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
KEEP_KEYS = (
    "PATH", "SYSTEMROOT", "COMSPEC", "PATHEXT", "TEMP", "TMP",
    "USERPROFILE", "APPDATA", "LOCALAPPDATA", "HOMEDRIVE", "HOMEPATH",
    "SystemDrive", "NUMBER_OF_PROCESSORS", "OS", "ProgramData",
    "ProgramFiles", "ProgramFiles(x86)", "WINDIR",
)


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: status_probe.py <out_prefix> [timeout_s]")
        return 2
    prefix = sys.argv[1]
    timeout_s = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    env = {k: os.environ[k] for k in KEEP_KEYS if k in os.environ}
    env["EUREKA_SELF_ITERATION_SUFFIX"] = "0"
    env["EUREKA_PROJECT_ROOT"] = ROOT
    # all other EUREKA_* intentionally absent (no offset/tag/self-iteration preset)
    cmd = [sys.executable, os.path.join(ROOT, "start_dev.py"),
           "--self-iteration", "--status", "--json"]
    t0 = time.time()
    try:
        proc = subprocess.run(
            cmd, cwd=ROOT, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout_s,
            creationflags=0x08000000,
        )
        rc, out, err, timed_out = proc.returncode, proc.stdout, proc.stderr, False
    except subprocess.TimeoutExpired as exc:
        rc = -9
        out = exc.stdout if isinstance(exc.stdout, str) else ""
        err = (exc.stderr if isinstance(exc.stderr, str) else "") + f"\nTIMEOUT after {timeout_s}s\n"
        timed_out = True
    elapsed = round(time.time() - t0, 2)
    parsed = None
    try:
        parsed = json.loads(out.strip().splitlines()[-1]) if out.strip() else None
    except Exception:
        parsed = None
    os.makedirs(os.path.dirname(prefix), exist_ok=True)
    with open(prefix + ".json", "w", encoding="utf-8") as fh:
        json.dump({
            "cmd": cmd, "env_keys": sorted(env.keys()),
            "rc": rc, "timed_out": timed_out, "elapsed_s": elapsed,
            "tag": parsed.get("tag") if isinstance(parsed, dict) else None,
            "offset": parsed.get("offset") if isinstance(parsed, dict) else None,
            "state_path": parsed.get("state_path") if isinstance(parsed, dict) else None,
            "status": parsed.get("status") if isinstance(parsed, dict) else None,
            "payload": parsed,
        }, fh, ensure_ascii=False, indent=2)
    with open(prefix + ".txt", "w", encoding="utf-8") as fh:
        fh.write(f"CMD: {cmd}\nCWD: {ROOT}\nRC: {rc}\nTIMED_OUT: {timed_out}\nELAPSED_S: {elapsed}\n")
        fh.write("\n===== STDOUT =====\n" + (out or "") + "\n===== STDERR =====\n" + (err or ""))
    print(json.dumps({
        "rc": rc, "timed_out": timed_out, "elapsed_s": elapsed,
        "tag": parsed.get("tag") if isinstance(parsed, dict) else None,
        "offset": parsed.get("offset") if isinstance(parsed, dict) else None,
        "state_path": parsed.get("state_path") if isinstance(parsed, dict) else None,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
