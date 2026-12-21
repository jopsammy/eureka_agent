"""f43 P2a kernel provider 通道 A 单测包装（经 test_entry_adapter.py 执行）。

- 本脚本只做「以 Python subprocess 调 node.exe 跑 vitest」；oracle 在 vitest 用例内。
- 退出码透传：0 = GREEN；非 0 = 测试失败（适配器记录 rc，产品结论由用例断言）。
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
TESTS = [
    "src/main/services/__tests__/KernelRuntimeProvider.test.ts",
]


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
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
        *TESTS,
    ]
    env = dict(os.environ)
    env["NODE_OPTIONS"] = "--max-old-space-size=256"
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
        timeout=110,
        creationflags=0x08000000,
    )
    elapsed = round(time.time() - started, 2)
    print(proc.stdout)
    print(json.dumps({"cmd": cmd, "rc": proc.returncode, "elapsed_s": elapsed}, ensure_ascii=False))
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
