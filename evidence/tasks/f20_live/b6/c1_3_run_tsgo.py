# -*- coding: utf-8 -*-
"""C1-3（F20 B6-2c）tsgo node 侧 typecheck 包装拉起器（python subprocess → pnpm.cmd）。

用法:
  python test_reports/f20_live/b6/c1_3_run_tsgo.py
输出落 test_reports/f20_live/b6/c1_3_tsgo_node.txt。
"""
import subprocess
import sys
import time
from pathlib import Path
import shutil

CHERRY = r"d:\eureka_agent\cherry-studio-v1.9"
OUT = Path(__file__).resolve().parent

# 装置无窗（E1）：spawn 一律带 CREATE_NO_WINDOW（禁可见 console 窗）。
NO_WINDOW = 0x08000000


def main() -> int:
    pnpm = shutil.which("pnpm.cmd")
    if not pnpm:
        raise SystemExit("missing executable: pnpm.cmd")
    cmd = [pnpm, "exec", "tsgo", "--noEmit", "-p", "tsconfig.node.json", "--composite", "false"]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=CHERRY, capture_output=True, text=True, encoding="utf-8", errors="replace", creationflags=NO_WINDOW)
    dt = time.time() - t0
    dest = OUT / "c1_3_tsgo_node.txt"
    with dest.open("w", encoding="utf-8") as fh:
        fh.write(f"# c1_3 tsgo node @ {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        fh.write(f"# cmd: {' '.join(cmd)}\n# cwd: {CHERRY}\n# exit={proc.returncode} elapsed={dt:.1f}s\n\n")
        fh.write(proc.stdout)
        if proc.stderr:
            fh.write("\n# ---- stderr ----\n")
            fh.write(proc.stderr)
    tail = "\n".join((proc.stdout + "\n" + proc.stderr).splitlines()[-20:])
    sys.stdout.buffer.write(f"exit={proc.returncode} elapsed={dt:.1f}s -> {dest}\n".encode("utf-8"))
    sys.stdout.buffer.write(tail.encode("utf-8", errors="replace") + b"\n")
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
