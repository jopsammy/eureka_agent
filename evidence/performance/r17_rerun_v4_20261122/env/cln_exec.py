# -*- coding: utf-8 -*-
"""CLN step runner: executes one exact cleanup command and records rc/output.

Usage: python cln_exec.py <label> -- <argv...>
Env: EUREKA_SPECTRUM_OFFSET=70 / EUREKA_INSTANCE_TAG=dev-70 injected.
No window (CREATE_NO_WINDOW). Bounded by --timeout (default 150s).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
ENV = ROOT / "test_reports" / "r17_rerun_v4_20261122" / "env"
NO_WINDOW = 0x08000000


def main():
    if len(sys.argv) < 4 or "--" not in sys.argv:
        print("usage: cln_exec.py <label> -- <argv...>", file=sys.stderr)
        return 2
    sep = sys.argv.index("--")
    label = sys.argv[1]
    argv = sys.argv[sep + 1:]
    timeout = 150.0
    if "--timeout" in sys.argv[:sep]:
        timeout = float(sys.argv[sys.argv.index("--timeout") + 1])
    env = dict(os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = "70"
    env["EUREKA_INSTANCE_TAG"] = "dev-70"
    t0 = time.monotonic()
    out = err = ""
    rc = None
    timed_out = False
    try:
        p = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout, env=env,
                           creationflags=NO_WINDOW, cwd=str(ROOT))
        rc, out, err = p.returncode, p.stdout or "", p.stderr or ""
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        out = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
        err = (exc.stderr or "") if isinstance(exc.stderr, str) else ""
        rc = "TIMEOUT"
    except Exception as exc:  # noqa: BLE001
        rc = "EXC"
        err = "%s: %s" % (type(exc).__name__, exc)
    payload = {
        "label": label,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "argv": argv,
        "env_injected": {"EUREKA_SPECTRUM_OFFSET": "70", "EUREKA_INSTANCE_TAG": "dev-70"},
        "timeout_s": timeout,
        "timed_out": timed_out,
        "duration_s": round(time.monotonic() - t0, 2),
        "rc": rc,
        "stdout": out,
        "stderr": err,
    }
    ENV.mkdir(parents=True, exist_ok=True)
    (ENV / (label + ".json")).write_text(json.dumps(payload, ensure_ascii=False, indent=1),
                                         encoding="utf-8")
    print(json.dumps({"label": label, "rc": rc, "timed_out": timed_out,
                      "duration_s": payload["duration_s"],
                      "stdout_head": out[:600], "stderr_head": err[:600]},
                     ensure_ascii=False, indent=1))
    return 0 if rc == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
