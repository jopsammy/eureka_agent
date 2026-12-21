# -*- coding: utf-8 -*-
"""把 GN-004 prompt（words.md）头部与权限相关段落转存为 ASCII 路径副本，供阅读。"""
from __future__ import annotations

import os

BASE = os.path.join(r"D:\eureka_agent\.trae\documents")
target = None
for d in os.listdir(BASE):
    if os.path.isdir(os.path.join(BASE, d)) and d.startswith("AC"):
        p = os.path.join(BASE, d, "words.md")
        if os.path.isfile(p):
            target = p
            break

out = os.path.join(r"D:\eureka_agent\test_reports\f24\close_gap", "_words_dump.txt")
if target is None:
    open(out, "w", encoding="utf-8").write("words.md not found")
else:
    text = open(target, encoding="utf-8").read()
    open(out, "w", encoding="utf-8").write(text)
    print("dumped", target, len(text))
