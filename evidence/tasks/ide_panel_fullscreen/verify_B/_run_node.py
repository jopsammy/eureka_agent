# -*- coding: utf-8 -*-
"""verify_B 通用 node 执行器——经 Python subprocess 调 node.exe，capture 落盘。
用法: python _run_node.py <outlog> <node script> [args...]"""
import os
import subprocess
import sys

MODULE = r"D:\eureka_agent\modules\模块8_IDE协同面"
REAL = os.path.realpath(MODULE)
outlog = sys.argv[1]
args = ["node.exe", sys.argv[2]] + sys.argv[3:]
r = subprocess.run(
    args,
    cwd=REAL,
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace",
    creationflags=0x08000000,
    timeout=290,
)
with open(outlog, "w", encoding="utf-8") as f:
    f.write("RC=%d\n" % r.returncode)
    f.write("CMD=%r\n" % (args,))
    f.write("STDOUT:\n%s\n" % (r.stdout or ""))
    f.write("STDERR:\n%s\n" % (r.stderr or ""))
print("RC=%d outlog=%s" % (r.returncode, outlog))
