"""生成 UTF-8 可读的 execution.py 事故前/现状 unified diff（diff 证据）。"""
from __future__ import annotations

import difflib
import os
import sys

FROZEN = (r"D:\eureka_agent\test_reports\instances\dev-343\userData\ide_panel"
          r"\baselines\session_1796441261100_vj0dkdt68.snap\D\eureka_agent"
          r"\modules\模块i_EurekaProkaryon\session\execution.py")
CURRENT = (r"D:\eureka_agent\modules\模块i_EurekaProkaryon\session\execution.py")
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = (sys.argv[1] if len(sys.argv) > 1
       else os.path.join(BASE, "verify_execution_diff_utf8.txt"))


def main() -> int:
    with open(FROZEN, encoding="utf-8") as fh:
        old = fh.read().splitlines()
    with open(CURRENT, encoding="utf-8") as fh:
        new = fh.read().splitlines()
    diff = list(difflib.unified_diff(old, new, fromfile="execution.py@incident",
                                     tofile="execution.py@current", n=3))
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(diff))
    added = sum(1 for line in diff if line.startswith("+") and not line.startswith("+++"))
    removed = sum(1 for line in diff if line.startswith("-") and not line.startswith("---"))
    hunks = sum(1 for line in diff if line.startswith("@@"))
    print("[ok] %s hunks=%d +%d -%d" % (OUT, hunks, added, removed))
    for line in diff:
        if line.startswith("@@"):
            print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
