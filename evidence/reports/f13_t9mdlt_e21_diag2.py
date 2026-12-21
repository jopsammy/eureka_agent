# -*- coding: utf-8 -*-
"""f13 E21 v2 前置：本地验证 rg 命中面 + TREE_IGNORED_DIRS + 深文件清单。"""
import json
import os
import re

# 1) TREE_IGNORED_DIRS（从 treeList.ts 提取）
src = open(r"d:/eureka_agent/cherry-studio-v1.9/src/main/services/idepanel/treeList.ts", encoding="utf-8").read()
m = re.search(r"TREE_IGNORED_DIRS[^=]*=\s*new Set\(([^)]*)\)", src, re.S)
ignore = re.findall(r"'([^']+)'", m.group(1)) if m else None
print("TREE_IGNORED_DIRS:", ignore)

# 2) 「器械脚本备稿」本地命中面（排除 ignore 目录）
pat = "器械脚本备稿"
hits = []
for dirpath, dirs, files in os.walk(r"d:/eureka_agent"):
    dirs[:] = [d for d in dirs if d not in (ignore or [])]
    for f in files:
        p = os.path.join(dirpath, f)
        try:
            if os.path.getsize(p) > 2 * 1024 * 1024:
                continue
            with open(p, encoding="utf-8", errors="ignore") as fh:
                if pat in fh.read():
                    hits.append(p.replace("\\", "/"))
        except Exception:
            pass
print("hits:", hits)

# 3) 深文件清单（test_reports 子目录等，depth>=3 的可控文件）
deep = []
for dirpath, dirs, files in os.walk(r"d:/eureka_agent/test_reports"):
    dirs[:] = [d for d in dirs if d not in (ignore or [])]
    for f in files:
        rel = os.path.join(dirpath, f).replace("\\", "/")
        depth = rel.count("/") - 2  # d:/eureka_agent = 0
        if depth >= 2 and os.path.getsize(rel) < 1024 * 1024:
            deep.append((depth, rel))
deep.sort(reverse=True)
print("deep files in test_reports (top 12):")
for d, p in deep[:12]:
    print(f"  depth={d} {p}")
