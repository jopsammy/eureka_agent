# -*- coding: utf-8 -*-
"""f13 T9-K E22 vitest 包装拉起器（循 f13_t9j_e21_runner.py 器械纪律：python → pnpm.cmd 包装，禁 node 裸调）。

用法: python f13_t9k_vitest_runner.py <label> [vitest args...]
"""
import subprocess
import sys
import time
from pathlib import Path

CWD = Path(r"d:\eureka_agent\cherry-studio-v1.9")
OUT = Path(r"d:\eureka_agent\test_reports")


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print("usage: runner.py <label> [vitest args...]", file=sys.stderr)
        return 2
    label, vitest_args = args[0], args[1:]
    cmd = ["pnpm.cmd", "exec", "vitest", "run", *vitest_args]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=str(CWD), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=1800)
    elapsed = time.time() - t0
    out = proc.stdout or ""
    err = proc.stderr or ""
    body = (
        f"# f13_t9k_vitest {label}\n"
        f"$ {' '.join(cmd)}\n"
        f"cwd: {CWD}\n"
        f"exit_code: {proc.returncode}\n"
        f"elapsed_s: {elapsed:.3f}\n"
        f"--- stdout ---\n{out}\n--- stderr ---\n{err}\n"
    )
    dest = OUT / f"f13_t9k_vitest_{label}.txt"
    dest.write_text(body, encoding="utf-8")
    tail = "\n".join(out.strip().splitlines()[-25:])
    print(f"[runner] {dest} exit={proc.returncode} elapsed={elapsed:.1f}s")
    print(tail)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
