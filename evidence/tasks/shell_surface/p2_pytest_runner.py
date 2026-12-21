"""P2 read v2 + capability manifest — adapter 入口：会话目录跑新增 + 回归 pytest。

adapter 负责代码级时间墙 / 资源门 / 证据契约；本脚本只做 pytest 调用，不替代判据。
"""

from __future__ import annotations

import os
import subprocess
import sys

TARGETS = [
    "test_read_v2.py",
    "test_capability_manifest.py",
    "test_system_env_hint.py",
    "test_prompt_assembly_system_hint.py",
    "test_bash_p1_spec.py",
    "test_bash_p0_hardening.py",
    "test_bash_process_tree.py",
    "test_task_bash.py",
]


def main() -> int:
    cwd = os.getcwd()
    return subprocess.call([sys.executable, "-m", "pytest", *TARGETS, "-q"], cwd=cwd)


if __name__ == "__main__":
    sys.exit(main())
