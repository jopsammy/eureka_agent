# -*- coding: utf-8 -*-
"""辅助统计：app_log_tail 中「桥 stderr」消息行计数 + 每轮探针行结构 + 时间线去重段"""
import json
import os
import re
from collections import Counter
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(ROOT, "..", ".."))
PKG = os.path.join(REPO, "field_archive", "field_20261229_github_500", "blackbox_20261229_163446")
CST = timezone(timedelta(hours=8))

with open(os.path.join(PKG, "app_log_tail.txt"), "r", encoding="utf-8", errors="replace") as f:
    txt = f.read()

lines = txt.splitlines()
print("tail lines:", len(lines))
m_counts = Counter()
msg_bridge = 0
for ln in lines:
    m = re.search(r'"message":"([^"]*)"', ln)
    if m:
        m_counts[m.group(1)] += 1
print("messages in tail:")
for k, v in m_counts.most_common(20):
    print(f"  {v:>4}  {k}")

# 逐轮结构：e35 一段连续行的模式
pat = re.compile(r'POST interrupt|F701a-adopt|GET message')
in_storm = [ln for ln in lines if pat.search(ln)]
print("e35 storm lines:", len(in_storm))

# 非风暴行的样本（看还有哪些类别）
others = [ln for ln in lines if not pat.search(ln) and 'e35-errsem-invalid' not in ln and 'Missing key' not in ln]
print("other lines:", len(others))
for ln in others[:15]:
    print("  -", ln[:220])
