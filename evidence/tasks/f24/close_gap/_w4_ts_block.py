# -*- coding: utf-8 -*-
"""W4 调试：提取 TS 中 'GN-004': { ... } 配置块原文。只读。"""
import re

p = r"D:\eureka_agent\cherry-studio-v1.9\src\main\services\OpenCodeKernelManager.ts"
src = open(p, encoding="utf-8").read()
start = src.index("'GN-004': {")
brace_idx = src.index("{", start)
depth = 0
end = None
for i in range(brace_idx, len(src)):
    if src[i] == "{":
        depth += 1
    elif src[i] == "}":
        depth -= 1
        if depth == 0:
            end = i + 1
            break
block = src[start:end]
print(block)
print()
print("== normalized ==")
print(re.sub(r"\s+", "", block))
