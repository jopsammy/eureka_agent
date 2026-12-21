# -*- coding: utf-8 -*-
"""B3 排查：扫描历史 jsdom 回归日志，核对 threeValue / f19e4 / xterm / i18next 失败是否基线形态。"""
import io
import os
import re
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = r"D:\eureka_agent\test_reports"
TARGETS = [
    "e4_green_final_jsdom.log",
    "e4_verify_final_jsdom.log",
    "e4_ablation_B.log",
    "e7a_baseline_jsdom.log",
    "e9_reg_jsdom.log",
    "e2_regression_renderer_full.log",
    "f13_t9i2_regression_renderer.txt",
    "f13_t9j3_regression_renderer.txt",
    "f13_t9k_vitest_regression_renderer.txt",
]
PAT = re.compile(r"Test Files.*|\d+ failed.*\(\d+\)|No .default. export|Cannot find module|HTMLCanvasElement", re.S)

found_paths = {}
for dp, dn, fn in os.walk(ROOT):
    for f in fn:
        if f in TARGETS:
            found_paths[f] = os.path.join(dp, f)

for f in TARGETS:
    p = found_paths.get(f)
    if not p:
        print(f, "MISSING")
        continue
    t = re.sub(r"\x1b\[[0-9;]*m", "", open(p, encoding="utf-8", errors="replace").read())
    print("=" * 30, f)
    for m in re.finditer(r"Test Files[^\n]*|\d+ failed[^\n]*\(\d+\)|No [^\n]*export is defined[^\n]*|Cannot find module[^\n]*", t):
        s = m.group(0).strip()
        if s:
            print("   ", s[:200])
    for name in ("loadAgentSessionMessages.threeValue", "loadAgentSessionMessages.f19e4", "messageThunk.f17r4"):
        i = t.find(name)
        if i >= 0:
            print("   ctx(%s):" % name, t[max(0, i - 200):i + 120].replace("\n", " | ")[:320])
