# -*- coding: utf-8 -*-
"""f24 B-07b exec leaf: pytest wrapper (code-level deadline + own-PID cleanup).

Usage: gen_run_pytest.py <pytest-target> [extra pytest args...]
Writes full output to <EXEC_ROOT>/exec_logs/pytest_<slug>.log and prints a
machine-readable summary line. Never spawns dev / kernel / bridge; only runs
deterministic unit/contract tests already selected by the B-07b ledger.
"""
import json
import os
import re
import subprocess
import sys
import time

ROOT = r"d:\eureka_agent"
EXEC_ROOT = os.path.join(ROOT, "test_reports", "s5_global_20261113", "f24_b07b_exec")
LOG_DIR = os.path.join(EXEC_ROOT, "exec_logs")
DEADLINE_S = float(os.environ.get("WRAP_DEADLINE_S", "100"))
NO_WINDOW = 0x08000000


def _slug(target):
    s = re.sub(r"[^A-Za-z0-9_.-]+", "_", target)
    return s.strip("_")[-80:]


def _kill_tree(pid):
    try:
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                       creationflags=NO_WINDOW, timeout=15,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def main():
    if len(sys.argv) < 2:
        print("usage: gen_run_pytest.py <target> [args]")
        return 2
    target = sys.argv[1]
    extra = sys.argv[2:]
    os.makedirs(LOG_DIR, exist_ok=True)
    log_path = os.path.join(LOG_DIR, "pytest_" + _slug(target) + ".log")
    argv = [sys.executable, "-m", "pytest", target, "-q", "--no-header",
            "-p", "no:cacheprovider"] + extra
    t0 = time.monotonic()
    with open(log_path, "w", encoding="utf-8", errors="replace") as f:
        f.write("CMD " + " ".join(argv) + "\n")
        f.flush()
        p = subprocess.Popen(argv, cwd=ROOT, stdout=f, stderr=subprocess.STDOUT,
                             creationflags=NO_WINDOW)
        rc = None
        timed_out = False
        try:
            while True:
                rc = p.poll()
                if rc is not None:
                    break
                if time.monotonic() - t0 > DEADLINE_S:
                    timed_out = True
                    _kill_tree(p.pid)
                    try:
                        rc = p.wait(timeout=20)
                    except Exception:
                        rc = -9
                    break
                time.sleep(0.25)
        finally:
            if p.poll() is None:
                _kill_tree(p.pid)
    wall = round(time.monotonic() - t0, 3)
    text = ""
    try:
        with open(log_path, "r", encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        pass
    passed = int((re.search(r"(\d+) passed", text) or [0, 0])[1] or 0)
    failed = int((re.search(r"(\d+) failed", text) or [0, 0])[1] or 0)
    errors = int((re.search(r"(\d+) error", text) or [0, 0])[1] or 0)
    summary = {
        "target": target,
        "exit_code": rc,
        "timed_out": timed_out,
        "wall_s": wall,
        "passed": passed,
        "failed": failed,
        "errors": errors,
        "log": os.path.relpath(log_path, ROOT),
    }
    print("PYTEST_SUMMARY " + json.dumps(summary, ensure_ascii=False))
    if timed_out:
        return 124
    return 0 if rc == 0 else (rc if isinstance(rc, int) and rc > 0 else 1)


if __name__ == "__main__":
    sys.exit(main())
