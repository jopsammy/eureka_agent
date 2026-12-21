# -*- coding: utf-8 -*-
"""f23 E5b-3：vitest.config.ts 登记新测试文件（renderer-browser include 显式清单）。"""
p = r"d:\eureka_agent\cherry-studio-v1.9\vitest.config.ts"
data = open(p, encoding="utf-8").read()
anchor = "            'src/renderer/src/pages/home/Messages/Tools/__tests__/AskUserQuestionCard.v7d.test.tsx',\n"
assert anchor in data, "anchor not found"
add = (
    "            // 2026-10-17 f23 E5b-3：核原生 question 卡接通 4c（B1 路线——分派 + 双出口 + string[][] 载荷；\n"
    "            // 变更档 .trae/documents/20261017_模块0_U0契约回传载荷扩展.md）\n"
    "            'src/renderer/src/pages/home/Messages/Tools/__tests__/KernelQuestionCard.e5b3.test.tsx',\n"
)
if "KernelQuestionCard.e5b3" not in data:
    data = data.replace(anchor, anchor + add, 1)
    open(p, "w", encoding="utf-8").write(data)
    print("vitest.config.ts patched")
else:
    print("already registered")
