"""P1 bash 参数面/spawn/诊断 — adapter 入口：会话目录跑回归 + 新增 pytest。

adapter 负责代码级时间墙 / 资源门 / 证据契约；本脚本只做 pytest 调用，不替代判据。
"""

from __future__ import annotations

import os
import subprocess
import sys

TARGETS = [
    "test_task_bash.py",
    "test_bash_process_tree.py",
    "test_bash_p0_hardening.py",
    "test_bash_p1_spec.py",
]


def main() -> int:
    cwd = os.getcwd()
    return subprocess.call([sys.executable, "-m", "pytest", *TARGETS, "-q"], cwd=cwd)


if __name__ == "__main__":
    sys.exit(main())
