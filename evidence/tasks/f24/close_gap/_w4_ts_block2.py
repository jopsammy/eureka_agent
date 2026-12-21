# -*- coding: utf-8 -*-
"""W4 调试：TS GN-004 块上下文（existingAgents 来源）。只读。"""
import re

p = r"D:\eureka_agent\cherry-studio-v1.9\src\main\services\OpenCodeKernelManager.ts"
src = open(p, encoding="utf-8").read()
i = src.index("'GN-004': {")
print("index:", i)
print(src[max(0, i - 3500):i + 200])
