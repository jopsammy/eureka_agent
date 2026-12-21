"""A 收窄守卫 — adapter 入口：按 argv 跑 pytest 目标。

adapter 负责代码级时间墙 / 资源门 / 证据契约；本脚本只做 pytest 调用，不替代判据。
"""

from __future__ import annotations

import os
import subprocess
import sys


def main() -> int:
    targets = sys.argv[1:]
    if not targets:
        print("no pytest targets given", file=sys.stderr)
        return 2
    return subprocess.call([sys.executable, "-m", "pytest", *targets, "-q"], cwd=os.getcwd())


if __name__ == "__main__":
    sys.exit(main())
