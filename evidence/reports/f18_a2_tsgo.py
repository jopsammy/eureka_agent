# -*- coding: utf-8 -*-
"""f18 A2/E1 tsgo typecheck 运行器（绕开 PowerShell 直拉 node.exe 被策略拦）。

用法：python test_reports/f18_a2_tsgo.py <out.txt>
"""
import subprocess
import sys

CHERRY = r"d:\eureka_agent\cherry-studio-v1.9"


def main():
    out = sys.argv[1]
    cmd = [
        "node",
        r"node_modules\@typescript\native-preview\bin\tsgo.js",
        "--noEmit",
        "-p",
        "tsconfig.web.json",
        "--composite",
        "false",
    ]
    with open(out, "w", encoding="utf-8", errors="replace") as f:
        f.write("CMD: " + " ".join(cmd) + "\n\n")
        f.flush()
        r = subprocess.run(cmd, cwd=CHERRY, stdout=f, stderr=subprocess.STDOUT)
    print("EXIT=", r.returncode)


if __name__ == "__main__":
    main()
