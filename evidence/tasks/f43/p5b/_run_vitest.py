"""f43 P5b 单测运行器（Python subprocess 调 node.exe 跑 vitest）。

用法: python _run_vitest.py <project> <log_path> <test_file> [<test_file> ...]
- project: main | renderer | renderer-browser
- log_path: 完整输出落盘路径（UTF-8）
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
    if len(argv) < 4:
        print(json.dumps({"status": "BLOCKED", "reason": "usage: <project> <log_path> <test_file>..."}))
        return 2
    project, log_path, tests = argv[1], argv[2], argv[3:]
    node = shutil.which("node") or shutil.which("node.exe")
    if not node:
        print(json.dumps({"status": "BLOCKED", "reason": "node.exe not found"}))
        return 2
    cmd = [
        node,
        "node_modules/vitest/vitest.mjs",
        "run",
        "--project",
        project,
        "--pool=threads",
        "--maxWorkers=1",
        "--minWorkers=1",
        "--reporter=verbose",
        *tests,
    ]
    env = dict(os.environ)
    env["NODE_OPTIONS"] = "--max-old-space-size=1024"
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
        timeout=290,
        creationflags=0x08000000,
    )
    elapsed = round(time.time() - started, 2)
    os.makedirs(os.path.dirname(log_path) or ".", exist_ok=True)
    with open(log_path, "w", encoding="utf-8") as fh:
        fh.write(proc.stdout)
        fh.write("\n" + json.dumps({"cmd": cmd, "rc": proc.returncode, "elapsed_s": elapsed}, ensure_ascii=False))
    print(json.dumps({"status": "PASS" if proc.returncode == 0 else "FAIL", "rc": proc.returncode, "elapsed_s": elapsed, "log": log_path}, ensure_ascii=False))
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv))
