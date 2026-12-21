# -*- coding: utf-8 -*-
"""f23 E5b-3：Python 侧测试运行器（pytest，经当前解释器 subprocess；输出 UTF-8 落盘）。

用法:
  python test_reports/f23/run_e5b3_pytest.py <label> [pytest args...]

例:
  python test_reports/f23/run_e5b3_pytest.py py_red modules/模块0_核适配层/test_u0.py

输出落 test_reports/f23/e5b3_<label>.log（stdout+stderr 全文），并回显尾部。
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"d:\eureka_agent")
OUT = Path(__file__).resolve().parent


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print("usage: run_e5b3_pytest.py <label> [pytest args...]", file=sys.stderr)
        return 2
    label, pytest_args = args[0], args[1:]
    cmd = [sys.executable, "-m", "pytest", *pytest_args]
    t0 = time.time()
    proc = subprocess.run(
        cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20 * 60
    )
    dt = time.time() - t0
    dest = OUT / f"e5b3_{label}.log"
    with dest.open("w", encoding="utf-8") as fh:
        fh.write(f"# f23 E5b-3 pytest {label} @ {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        fh.write(f"# cmd: {' '.join(cmd)}\n# cwd: {ROOT}\n# exit={proc.returncode} elapsed={dt:.1f}s\n\n")
        fh.write(proc.stdout or "")
        if proc.stderr:
            fh.write("\n# ---- stderr ----\n")
            fh.write(proc.stderr)
    tail = "\n".join((proc.stdout or "").splitlines()[-25:])
    sys.stdout.buffer.write(f"exit={proc.returncode} elapsed={dt:.1f}s -> {dest}\n".encode("utf-8"))
    sys.stdout.buffer.write(tail.encode("utf-8", errors="replace") + b"\n")
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
