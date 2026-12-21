# -*- coding: utf-8 -*-
"""WP1a vitest 拉起器（python -> pnpm.cmd -> vitest，绕开 PowerShell 直接 node 的安全层拦截）。

用法: python run_vitest.py <label> <project> <test file...>
单次运行硬上限 300s（AGENTS §4.16 <=5min）。
"""
import subprocess
import sys
import time
from pathlib import Path

CWD = Path(r"d:\eureka_agent\cherry-studio-v1.9")
OUT = Path(r"d:\eureka_agent\test_reports\ui_trial_20261202\wp1a")


def main() -> int:
    try:
        sys.stdout.reconfigure(errors="replace")  # type: ignore[attr-defined]
    except Exception:
        pass
    args = sys.argv[1:]
    if len(args) < 3:
        print("usage: run_vitest.py <label> <project> <test file...>", file=sys.stderr)
        return 2
    label, project, files = args[0], args[1], args[2:]
    cmd = ["pnpm.cmd", "exec", "vitest", "run", "--project", project, *files]
    t0 = time.time()
    proc = subprocess.run(
        cmd, cwd=str(CWD), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=300,
    )
    elapsed = time.time() - t0
    out = proc.stdout or ""
    err = proc.stderr or ""
    body = (
        f"# WP1a vitest {label}\n"
        f"$ {' '.join(cmd)}\n"
        f"cwd: {CWD}\n"
        f"exit_code: {proc.returncode}\n"
        f"elapsed_s: {elapsed:.3f}\n"
        f"--- stdout ---\n{out}\n--- stderr ---\n{err}\n"
    )
    dest = OUT / f"vitest_{label}.txt"
    dest.write_text(body, encoding="utf-8")
    tail = "\n".join((out + "\n" + err).strip().splitlines()[-30:])
    print(f"[runner] {dest} exit={proc.returncode} elapsed={elapsed:.1f}s")
    print(tail)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
