# -*- coding: utf-8 -*-
"""C1-3（F20 B6-2c）vitest 包装拉起器（器械纪律：python subprocess → pnpm.cmd 包装）。

用法:
  python test_reports/f20_live/b6/c1_3_run_vitest.py <label> [vitest args...]

输出落 test_reports/f20_live/b6/c1_3_<label>.log。
"""
import subprocess
import sys
import time
from pathlib import Path

CHERRY = r"d:\eureka_agent\cherry-studio-v1.9"
OUT = Path(__file__).resolve().parent

# 装置无窗（E1）：spawn 一律带 CREATE_NO_WINDOW（禁可见 console 窗）。
NO_WINDOW = 0x08000000


def which(exe: str) -> str:
    import shutil

    found = shutil.which(exe)
    if not found:
        raise SystemExit(f"missing executable: {exe}")
    return found


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print("usage: c1_3_run_vitest.py <label> [vitest args...]", file=sys.stderr)
        return 2
    label, vitest_args = args[0], args[1:]
    cmd = [which("pnpm.cmd"), "exec", "vitest", "run", *vitest_args]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
    dt = time.time() - t0
    dest = OUT / f"c1_3_{label}.log"
    with dest.open("w", encoding="utf-8") as fh:
        fh.write(f"# c1_3 vitest {label} @ {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        fh.write(f"# cmd: {' '.join(cmd)}\n# cwd: {CHERRY}\n# exit={proc.returncode} elapsed={dt:.1f}s\n\n")
        fh.write(proc.stdout)
        if proc.stderr:
            fh.write("\n# ---- stderr ----\n")
            fh.write(proc.stderr)
    tail = "\n".join(proc.stdout.splitlines()[-24:])
    sys.stdout.buffer.write(f"exit={proc.returncode} elapsed={dt:.1f}s -> {dest}\n".encode("utf-8"))
    sys.stdout.buffer.write(tail.encode("utf-8", errors="replace") + b"\n")
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
