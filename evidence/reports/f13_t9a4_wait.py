# -*- coding: utf-8 -*-
"""轮询等待 vitest 输出文件出现汇总行（Test Files），超时退出码 2。"""
import re
import sys
import time

p = sys.argv[1]
timeout = int(sys.argv[2]) if len(sys.argv) > 2 else 900
deadline = time.time() + timeout
while time.time() < deadline:
    try:
        t = open(p, encoding="utf-8", errors="replace").read()
        if "Test Files" in t:
            print("DONE")
            sys.exit(0)
    except FileNotFoundError:
        pass
    time.sleep(10)
print("TIMEOUT")
sys.exit(2)
