# -*- coding: utf-8 -*-
"""W4 复算：编译产物 GN-004 write/edit/delete/bash 键序（E3 canonical）。只读。"""
import sys, os, json
ROOT = r"D:\eureka_agent"
sys.path.insert(0, os.path.join(ROOT, "modules"))
sys.path.insert(0, os.path.join(ROOT, "modules", "模块3_控制面闸门"))

import importlib
mc = importlib.import_module("模块3_控制面闸门.madoka_compiler")

ruleset = mc.compile_ruleset(mc.DEFAULT_DECLARATIONS)
gn = ruleset["agent"]["GN-004"]["permission"]
for tool in ("write", "edit", "delete", "bash", "read"):
    print("==", tool, "==")
    for k, v in gn.get(tool, {}).items():
        print("  ", repr(k), "->", v)

# merged（生产形）对照
merged = mc.merge_into_opencode({"agent": {}}, mc.DEFAULT_DECLARATIONS)
mgn = merged["agent"]["GN-004"]["permission"]
print()
print("== merged GN-004 write ==")
for k, v in mgn.get("write", {}).items():
    print("  ", repr(k), "->", v)
print("== merged GN-004 bash ==")
for k, v in mgn.get("bash", {}).items():
    print("  ", repr(k), "->", v)
