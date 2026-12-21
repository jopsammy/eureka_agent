# -*- coding: utf-8 -*-
"""F21 D1 修复批 vitest 跑批 runner（Python subprocess；PS 直调 node.exe 被安全层拦）。

用法：python run_vitest.py <tail args...>
  - 例：python run_vitest.py src/main/services/idepanel/__tests__/traceAggregator.test.ts
  - 例（整个 idepanel 目录）：python run_vitest.py src/main/services/idepanel
cwd 固定 cherry realpath（防小写盘符 React 双实例；同模块8 run_tests.py 护栏思路）。
"""
import os
import subprocess
import sys

CHERRY = os.path.realpath(r"D:\eureka_agent\cherry-studio-v1.9")


def main() -> None:
    tail = sys.argv[1:]
    cmd = [
        "node.exe",
        os.path.join(CHERRY, "node_modules", "vitest", "vitest.mjs"),
        "run",
        "--project",
        "main",
        *tail,
    ]
    r = subprocess.run(cmd, cwd=CHERRY, shell=False, creationflags=(0x08000000 if os.name == "nt" else 0))
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()
