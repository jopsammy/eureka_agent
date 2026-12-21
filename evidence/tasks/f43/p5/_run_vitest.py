"""f43 P5 通道 A 单测运行器（Python subprocess 调 node.exe 跑 vitest main project）。

用法: python _run_vitest.py <test_file> [<test_file> ...]
退出码透传；oracle 在 vitest 用例内。
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"


def main(argv: list[str]) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    tests = argv[1:]
    if not tests:
        print(json.dumps({"status": "BLOCKED", "reason": "no test files provided"}))
        return 2
    node = shutil.which("node") or shutil.which("node.exe")
    if not node:
        print(json.dumps({"status": "BLOCKED", "reason": "node.exe not found on PATH"}))
        return 2
    cmd = [
        node,
        "node_modules/vitest/vitest.mjs",
        "run",
        "--project",
        "main",
        "--pool=threads",
        "--maxWorkers=1",
        "--minWorkers=1",
        *tests,
    ]
    env = dict(os.environ)
    env["NODE_OPTIONS"] = "--max-old-space-size=512"
    started = time.time()
    proc = subprocess.run(
        cmd,
        cwd=CHERRY,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=280,
        creationflags=0x08000000,
    )
    elapsed = round(time.time() - started, 2)
    print(proc.stdout)
    print(json.dumps({"cmd": cmd, "rc": proc.returncode, "elapsed_s": elapsed}, ensure_ascii=False))
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv))
