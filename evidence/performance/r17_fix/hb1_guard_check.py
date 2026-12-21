"""R17-FIX HB-1 time-wall guard check (2026-11-20).

Purpose
-------
Prove the W16 batch driver's code-level time-wall guard is real and load-bearing:

- RED (ablation, popper-sword-coding method #7): a control copy with the guard
  thresholds neutralised (300/120/30 -> 10000) ACCEPTS `--whole-s 301`
  (pre-fix behaviour). Empty schedule => no case is spawned, so this is safe.
- GREEN: the fixed driver REJECTS `--whole-s 301`, `--per-case-s 118`,
  `--stall-s 31` with exit code 2 before any spawn.
- DEFAULTS: source defaults are 285.0 / 112 / 30.0 (compliant).

Exit 0 = all expectations met. Any mismatch = exit 1 (red/inconclusive).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DRIVER = os.path.join(ROOT, "test_reports", "r17", "paired", "w16", "batch_driver_w16.py")
OUT = os.path.join(ROOT, "test_reports", "r17_fix", "hb1_guard_check")


def run(driver: str, args: list[str]) -> tuple[int, str, str]:
    cp = subprocess.run(
        [sys.executable, driver, *args],
        capture_output=True,
        text=True,
        timeout=60,
        creationflags=0x08000000,
        cwd=ROOT,
    )
    return cp.returncode, cp.stdout, cp.stderr


def main() -> int:
    os.makedirs(OUT, exist_ok=True)
    src = open(DRIVER, "r", encoding="utf-8").read()

    defaults = {
        "whole_s_285": bool(re.search(r'add_argument\("--whole-s",\s*type=float,\s*default=285\.0\)', src)),
        "per_case_s_112": bool(re.search(r'add_argument\("--per-case-s",\s*type=int,\s*default=112\)', src)),
        "stall_s_30": bool(re.search(r'add_argument\("--stall-s",\s*type=float,\s*default=30\.0\)', src)),
    }

    control = src.replace("if a.whole_s > 300:", "if a.whole_s > 10000:")
    control = control.replace("if a.per_case_s + 8 > 120:", "if a.per_case_s + 8 > 10000:")
    control = control.replace("if a.stall_s > 30:", "if a.stall_s > 10000:")
    control_path = os.path.join(OUT, "batch_driver_w16_guard_ablation.py")
    with open(control_path, "w", encoding="utf-8") as fh:
        fh.write(control)

    with tempfile.TemporaryDirectory(prefix="hb1_") as td:
        common = ["--schedule", "", "--prefix", "ctrl", "--summary", os.path.join(td, "s.json")]

        red_rc, red_out, red_err = run(control_path, ["--whole-s", "301", *common])
        red_accepts = red_rc == 0

        green_whole = run(DRIVER, ["--whole-s", "301", *common])
        green_case = run(DRIVER, ["--per-case-s", "118", *common])
        green_stall = run(DRIVER, ["--stall-s", "31", *common])

    checks = {
        "defaults": defaults,
        "defaults_ok": all(defaults.values()),
        "red_control_accepts_301": red_accepts,
        "red_control_rc": red_rc,
        "green_whole_301_rejected": green_whole[0] == 2 and "whole_s>300 rejected" in green_whole[1],
        "green_per_case_118_rejected": green_case[0] == 2 and "per_case_s>112 rejected" in green_case[1],
        "green_stall_31_rejected": green_stall[0] == 2 and "stall_s>30 rejected" in green_stall[1],
        "control_ablation_red_output": (red_out or red_err)[:300],
    }
    ok = (
        checks["defaults_ok"]
        and checks["red_control_accepts_301"]
        and checks["green_whole_301_rejected"]
        and checks["green_per_case_118_rejected"]
        and checks["green_stall_31_rejected"]
    )
    checks["ok"] = ok
    with open(os.path.join(OUT, "result.json"), "w", encoding="utf-8") as fh:
        json.dump(checks, fh, ensure_ascii=False, indent=2)
    print(json.dumps(checks, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
