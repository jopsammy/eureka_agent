# -*- coding: utf-8 -*-
"""f13 T9-K E22 pytest 包装拉起器（循 f13_t9j_e21_runner.py 器械纪律：python 落盘，禁 PowerShell Out-File）。

用法: python f13_t9k_pytest_runner.py <label> [pytest args...]
  label = 输出文件标签（red/green/regression 等）；其余参数透传 pytest（无 = 域内三文件）
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"d:\eureka_agent")
OUT = Path(r"d:\eureka_agent\test_reports")
DEFAULT_ARGS = [
    "modules/模块3_控制面闸门/test_e22_advisory_routing.py",
    "modules/模块0_核适配层/test_e22_consumer_advisory.py",
    "modules/模块3_控制面闸门/test_madoka_orchestrator.py",
    "modules/模块3_控制面闸门/test_submission_store.py",
    "modules/模块3_控制面闸门/test_gn004_dispatch.py",
    "modules/模块3_控制面闸门/test_s3a_e2e_submission.py",
    "modules/模块0_核适配层/test_u0_governance_submission.py",
    "modules/模块5_独立评测调度/test_s3b_e2e.py",
    "modules/模块5_独立评测调度/test_u5.py",
    "-v",
    "--tb=short",
    "-p",
    "no:cacheprovider",
]


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print("usage: runner.py <label> [pytest args...]", file=sys.stderr)
        return 2
    label, pytest_args = args[0], args[1:]
    cmd = [sys.executable, "-m", "pytest", *(pytest_args or DEFAULT_ARGS)]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=1800)
    elapsed = time.time() - t0
    out = proc.stdout or ""
    err = proc.stderr or ""
    body = (
        f"# f13_t9k_pytest {label}\n"
        f"$ {' '.join(cmd)}\n"
        f"cwd: {ROOT}\n"
        f"exit_code: {proc.returncode}\n"
        f"elapsed_s: {elapsed:.3f}\n"
        f"--- stdout ---\n{out}\n--- stderr ---\n{err}\n"
    )
    dest = OUT / f"f13_t9k_pytest_{label}.txt"
    dest.write_text(body, encoding="utf-8")
    tail = "\n".join(out.strip().splitlines()[-30:])
    print(f"[runner] {dest} exit={proc.returncode} elapsed={elapsed:.1f}s")
    print(tail)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
