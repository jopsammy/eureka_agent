# -*- coding: utf-8 -*-
"""f23 V7d：question 渲染对齐测试运行器（经 Python subprocess 调 pnpm.cmd，禁 node 裸调）。

用法:
  python test_reports/f23/run_v7d_browser.py <label> [vitest args...]

例:
  python test_reports/f23/run_v7d_browser.py red --project renderer-browser AskUserQuestionCard.v7d U6QuestionCard

输出落 test_reports/f23/v7d_<label>.log（stdout+stderr 全文），并回显尾部。
"""
import subprocess
import sys
import time
from pathlib import Path

CHERRY = r"d:\eureka_agent\cherry-studio-v1.9"
OUT = Path(__file__).resolve().parent


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print("usage: run_v7d_browser.py <label> [vitest args...]", file=sys.stderr)
        return 2
    label, vitest_args = args[0], args[1:]
    cmd = ["pnpm.cmd", "exec", "vitest", "run", *vitest_args]
    t0 = time.time()
    proc = subprocess.run(
        cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20 * 60
    )
    dt = time.time() - t0
    dest = OUT / f"v7d_{label}.log"
    with dest.open("w", encoding="utf-8") as fh:
        fh.write(f"# f23 V7d vitest {label} @ {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        fh.write(f"# cmd: {' '.join(cmd)}\n# cwd: {CHERRY}\n# exit={proc.returncode} elapsed={dt:.1f}s\n\n")
        fh.write(proc.stdout or "")
        if proc.stderr:
            fh.write("\n# ---- stderr ----\n")
            fh.write(proc.stderr)
    tail = "\n".join((proc.stdout or "").splitlines()[-30:])
    sys.stdout.buffer.write(f"exit={proc.returncode} elapsed={dt:.1f}s -> {dest}\n".encode("utf-8"))
    sys.stdout.buffer.write(tail.encode("utf-8", errors="replace") + b"\n")
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
