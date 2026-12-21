# -*- coding: utf-8 -*-
"""W4 观察项复核：A3 声明层对 GN-004 write sandbox/public 的求值（具体组优先 vs 兜底组）。

只读（安装默认声明到 U3 内存注册表，不写任何文件；进程结束即消失）。
"""
import sys

sys.path.insert(0, r"D:\eureka_agent\modules")
sys.path.insert(0, r"D:\eureka_agent\modules\模块3_控制面闸门")

import importlib

a3 = importlib.import_module("模块3_控制面闸门.a3_declaration")

a3.install_default_declarations()


def ctx(agent, action, resource):
    return {"agent": agent, "action": action, "resource": resource, "session_id": "ses_w4_probe"}


cases = [
    ("GN-004", "write", "sandbox/public/x.json"),
    ("GN-004", "write", "sandbox/verify.py"),
    ("GN-004", "write", "public/x.json"),
    ("GN-004", "write", ".anchors/x.json"),
    ("GN-004", "write", "notes/x.md"),
    ("eureka", "write", "sandbox/public/x.json"),
]
for agent, action, resource in cases:
    print(f"A3 ({agent}, {action}, {resource}) -> {a3.evaluate(ctx(agent, action, resource))}")
