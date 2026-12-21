"""Run cherry vitest with an explicit config file (W4 receipt-shape check)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
NODE = r"C:\Program Files\nodejs\node.exe"


def main() -> int:
    config, out_file = sys.argv[1], sys.argv[2]
    timeout_s = int(sys.argv[3]) if len(sys.argv) > 3 else 180
    node = NODE if os.path.exists(NODE) else "node.exe"
    vitest = os.path.join(CHERRY, "node_modules", "vitest", "vitest.mjs")
    cmd = [node, vitest, "run", "--config", config]
    env = dict(os.environ)
    env.setdefault("CI", "1")
    t0 = time.time()
    try:
        proc = subprocess.run(cmd, cwd=CHERRY, env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout_s)
        rc, stdout, stderr, timed_out = proc.returncode, proc.stdout, proc.stderr, False
    except subprocess.TimeoutExpired as exc:
        rc, timed_out = -9, True
        stdout = exc.stdout if isinstance(exc.stdout, str) else ""
        stderr = (exc.stderr if isinstance(exc.stderr, str) else "") + f"\nTIMEOUT {timeout_s}s\n"
    elapsed = time.time() - t0
    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as fh:
        fh.write(f"CMD: {cmd}\nCWD: {CHERRY}\nTIMEOUT_S: {timeout_s}\nELAPSED_S: {elapsed:.2f}\n")
        fh.write(f"TIMED_OUT: {timed_out}\nRC: {rc}\n===== STDOUT =====\n{stdout or ''}\n")
        fh.write(f"===== STDERR =====\n{stderr or ''}\n")
    print(json.dumps({"rc": rc, "timed_out": timed_out, "elapsed_s": round(elapsed, 2), "out": out_file}))
    return rc


if __name__ == "__main__":
    sys.exit(main())
