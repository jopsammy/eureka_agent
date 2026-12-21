# -*- coding: utf-8 -*-
"""通道 A 证据包装（TUI 多开，2026-12-08）：main 单测 + renderer-browser 单测。

唯一入口：经 test_reports/_harness/test_entry_adapter.py 调用。
本脚本内建代码级整体时间墙（WHOLE_DEADLINE）+ 每命令可中断等待 + 超时按 PID 树精确终止；
任一命令失败 → 非零退出。禁止按进程名杀（仅按自身子进程 PID）。
"""
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

CWD = r"d:\eureka_agent\cherry-studio-v1.9"
WHOLE_DEADLINE = time.monotonic() + 115.0  # code-level wall（适配器 case wall = 120s）
NO_WINDOW = 0x08000000 if os.name == "nt" else 0

COMMANDS = [
    [
        "pnpm.cmd",
        "vitest",
        "run",
        "--project",
        "main",
        "src/main/services/__tests__/EurekaTuiLauncher.multi.test.ts",
        "src/main/services/__tests__/EurekaTuiLauncher.w41.test.ts",
    ],
    [
        "pnpm.cmd",
        "vitest",
        "run",
        "--project",
        "renderer-browser",
        "src/renderer/src/pages/agents/components/__tests__/SemGuiBrandLaunch.f702.test.tsx",
    ],
]


def run(cmd, budget):
    print(">>>", " ".join(cmd), flush=True)
    proc = subprocess.Popen(
        cmd,
        cwd=CWD,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=NO_WINDOW,
    )
    try:
        out, _ = proc.communicate(timeout=budget)
    except subprocess.TimeoutExpired:
        try:
            proc.kill()
        except Exception:
            pass
        try:
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                creationflags=NO_WINDOW,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass
        try:
            out, _ = proc.communicate(timeout=10)
        except Exception:
            out = ""
        sys.stdout.write(out or "")
        print(f"DEADLINE_EXCEEDED cmd={cmd[2:]} budget={budget:.1f}s", flush=True)
        return 124
    sys.stdout.write(out or "")
    print("RC =", proc.returncode, flush=True)
    return proc.returncode


def main():
    rc = 0
    for cmd in COMMANDS:
        remaining = WHOLE_DEADLINE - time.monotonic()
        if remaining <= 1.0:
            print("WHOLE_DEADLINE_EXCEEDED before", cmd[2:4], flush=True)
            rc = rc or 124
            break
        budget = min(remaining, 110.0)
        result = run(cmd, budget)
        rc = rc or result
    return rc


if __name__ == "__main__":
    sys.exit(main())
