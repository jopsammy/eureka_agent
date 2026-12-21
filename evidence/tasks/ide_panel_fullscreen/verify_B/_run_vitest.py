# -*- coding: utf-8 -*-
"""verify_B 独立重跑辅助——经 Python subprocess 调 node.exe，capture 输出落盘。
不修改产品代码；cwd 归一到 realpath（复刻 run_tests.py 盘符大小写护栏）。
用法: python _run_vitest.py <outlog> <vitest args...>"""
import os
import subprocess
import sys

MODULE = r"D:\eureka_agent\modules\模块8_IDE协同面"
REAL = os.path.realpath(MODULE)
outlog = sys.argv[1]
vitest = os.path.join(REAL, "node_modules", "vitest", "vitest.mjs")
args = ["node.exe", vitest] + sys.argv[2:]
r = subprocess.run(
    args,
    cwd=REAL,
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace",
    creationflags=0x08000000,
    timeout=280,
)
with open(outlog, "w", encoding="utf-8") as f:
    f.write("RC=%d\n" % r.returncode)
    f.write("CMD=%r\n" % (args,))
    f.write("STDOUT:\n%s\n" % (r.stdout or ""))
    f.write("STDERR:\n%s\n" % (r.stderr or ""))
print("RC=%d outlog=%s" % (r.returncode, outlog))
