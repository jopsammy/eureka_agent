"""f43 robustness3：冷启 provider/manager/mode-control 通道 A 单测包装。

经 `test_reports/_harness/test_entry_adapter.py` 执行；内含代码级 deadline（子进程 timeout），
单次 ≤110s（远低于 5min 上限）。运行 vitest main project（不启真实核/桥，不依赖网络）。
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
    "src/main/services/__tests__/BridgeRuntimeProvider.test.ts",
    "src/main/services/__tests__/EurekaRuntimeManager.test.ts",
    "src/main/services/__tests__/EurekaModeControlService.test.ts",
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
    env["NODE_OPTIONS"] = "--max-old-space-size=768"
    started = time.time()
    try:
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
    except subprocess.TimeoutExpired as exc:
        print(json.dumps({"status": "TIMEOUT", "timeout_s": 110, "detail": str(exc)}))
        return 3
    elapsed = round(time.time() - started, 2)
    print(proc.stdout)
    print(json.dumps({"cmd": cmd, "rc": proc.returncode, "elapsed_s": elapsed}, ensure_ascii=False))
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
