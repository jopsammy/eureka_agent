# -*- coding: utf-8 -*-
"""W4 调试：检查全局 opencode.json 顶层 permission 与 agent 键清单。只读。"""
import json, os

p = os.path.join(os.path.expanduser("~"), ".config", "opencode", "opencode.json")
d = json.load(open(p, encoding="utf-8"))
print("top-level keys:", list(d.keys()))
for k in list(d.keys()):
    if k == "permission":
        print("TOP-LEVEL permission:", json.dumps(d[k], ensure_ascii=False)[:500])
print("agents:", list(d.get("agent", {}).keys()))
