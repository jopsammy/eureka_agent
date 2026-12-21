# -*- coding: utf-8 -*-
"""f13 T9-A.4 通道 A 对账：改前 baseline vs 改后 postfix 的 renderer vitest 汇总与失败集差分。"""
import os
import re
import sys

A = r"d:\eureka_agent\test_reports\f13_t9a4_channelA_baseline.txt"
B = r"d:\eureka_agent\test_reports\f13_t9a4_channelA_postfix.txt"
OUT = r"d:\eureka_agent\test_reports\f13_t9a4_channelA_diff.txt"


def parse(path):
    t = open(path, encoding="utf-8", errors="replace").read()
    t = re.sub(r"\x1b\[[0-9;]*m", "", t)
    summary = [ln.strip() for ln in t.splitlines() if re.search(r"Test Files|Tests  |Duration|Start at", ln)]
    fails = sorted(set(re.findall(r"FAIL\s+renderer\s+(\S+)", t)))
    return summary, fails


sa, fa = parse(A)
sb, fb = parse(B)
lines = []
lines.append("== 改前 baseline ==")
lines += sa
lines.append(f"failed_files={len(fa)}")
lines.append("== 改后 postfix ==")
lines += sb
lines.append(f"failed_files={len(fb)}")
new_fail = [f for f in fb if f not in fa]
fixed = [f for f in fa if f not in fb]
lines.append("== 新增失败文件（改后出现、改前没有）==")
lines += new_fail or ["(none)"]
lines.append("== 改后消失的旧失败文件 ==")
lines += fixed or ["(none)"]
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("written", OUT, "new_fail=", len(new_fail))
sys.exit(0)
