# -*- coding: utf-8 -*-
"""启动 soak.py（detached + 无窗），立即返回。用于规避单条命令超时。

用法: python launch_soak.py <run_id> [smoke]
产物: soak.stdout.log / soak.stderr.log；打印 launcher 记录的 soak pid。
"""
import os
import subprocess
import sys
import time

REPO = r"D:\eureka_agent"
PYTHON_EXE = r"D:\miniconda3\python.exe"
SOAK = os.path.join(REPO, "test_reports", "longrun_soak", "wave1", "L-B", "soak.py")
LB_DIR = os.path.dirname(SOAK)
DETACHED = 0x00000008
NO_WINDOW = 0x08000000
NEW_GROUP = 0x00000200
BREAKAWAY = 0x01000000


def main():
    run_id = sys.argv[1] if len(sys.argv) > 1 else time.strftime("%Y%m%d_%H%M%S")
    smoke = "--smoke" in sys.argv or "smoke" in sys.argv
    args = [PYTHON_EXE, SOAK, "--run-id", run_id]
    if smoke:
        args.append("--smoke")
    out = open(os.path.join(LB_DIR, "soak.stdout.log"), "w", encoding="utf-8",
               errors="replace")
    err = open(os.path.join(LB_DIR, "soak.stderr.log"), "w", encoding="utf-8",
               errors="replace")
    flags = DETACHED | NO_WINDOW | NEW_GROUP
    try:
        p = subprocess.Popen(args, cwd=REPO, stdout=out, stderr=err,
                             stdin=subprocess.DEVNULL,
                             creationflags=flags | BREAKAWAY)
    except Exception:
        p = subprocess.Popen(args, cwd=REPO, stdout=out, stderr=err,
                             stdin=subprocess.DEVNULL, creationflags=flags)
    with open(os.path.join(LB_DIR, "soak.pid"), "w", encoding="ascii") as fh:
        fh.write(str(p.pid))
    print("SOAK_PID", p.pid, "RUN_ID", run_id, "SMOKE", smoke)


if __name__ == "__main__":
    main()
