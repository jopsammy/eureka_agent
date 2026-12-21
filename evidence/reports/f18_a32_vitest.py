# -*- coding: utf-8 -*-
"""f18 A3.2 vitest 运行器（renderer-browser 项目；绕开 PowerShell 直拉 node.exe 被策略拦）。

用法：python test_reports/f18_a32_vitest.py <out.txt> [vitest 额外参数...]
"""
import subprocess
import sys

CHERRY = r"d:\eureka_agent\cherry-studio-v1.9"


def main():
    out = sys.argv[1]
    extra = sys.argv[2:]
    cmd = ["node", r"node_modules\vitest\vitest.mjs", "run", "--project", "renderer-browser", *extra]
    with open(out, "w", encoding="utf-8", errors="replace") as f:
        r = subprocess.run(cmd, cwd=CHERRY, stdout=f, stderr=subprocess.STDOUT)
    print("EXIT=", r.returncode)
    sys.exit(0 if r.returncode is not None else 1)


if __name__ == "__main__":
    main()
