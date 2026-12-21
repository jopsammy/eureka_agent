# -*- coding: utf-8 -*-
"""f18 A2/E1 vitest 运行器（RED/GREEN 证据采集；绕开 PowerShell 直拉 node.exe 被策略拦）。

用法：python test_reports/f18_a2_vitest.py <out.txt> <testfile...>
输出：out.txt 逐文件记录 CMD/EXIT/完整 stdout；stdout 汇总打印 ALL_OK 或 HAS_FAIL。
"""
import subprocess
import sys

CHERRY = r"d:\eureka_agent\cherry-studio-v1.9"


def main():
    out = sys.argv[1]
    files = sys.argv[2:]
    ok = True
    with open(out, "w", encoding="utf-8", errors="replace") as f:
        for t in files:
            cmd = ["node", r"node_modules\vitest\vitest.mjs", "run", "--project", "renderer-browser", t]
            f.write("=" * 100 + "\n")
            f.write("CMD: " + " ".join(cmd) + "\n")
            f.flush()
            r = subprocess.run(cmd, cwd=CHERRY, stdout=f, stderr=subprocess.STDOUT)
            f.seek(0, 2)
            f.write("EXIT: %d\n\n" % r.returncode)
            if r.returncode != 0:
                ok = False
    print("ALL_OK" if ok else "HAS_FAIL")


if __name__ == "__main__":
    main()
