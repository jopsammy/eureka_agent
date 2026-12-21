# -*- coding: utf-8 -*-
"""F20-B6-1 离线分析：从 b6_1_probe2.json 提取块翻转时间线（供定位报告）。"""
from __future__ import annotations

import datetime
import io
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

P = r"D:\eureka_agent\test_reports\f20_live\wave\b6_1_probe2.json"
d = json.load(io.open(P, encoding="utf-8"))


def hh(w):
    if w > 1e12:
        w = w / 1000.0
    return datetime.datetime.fromtimestamp(w).strftime("%H:%M:%S.%f")[:12]


c1 = d["cases"]["stop_natural_a1"]
click = c1["t_click_wall"]
print("== case1 stop ==")
print("click:", hh(click), "wall=", click)
print("children:", c1["children"])
samples = c1["probe"]["samples"]
print("samples n:", len(samples), "entChanges:", c1["probe"]["entChanges"], "msgsChanges:", c1["probe"]["msgsChanges"])

# 本跑三块 cherry 尾串（来自 main_log/P2 与 peek）
targets = ["rnzk40u7", "4wbhnbeu", "kmr6wy6s", "fyxslddh"]
last = {}
for s in samples:
    for b in s["b"]:
        c = b["c"]
        if c in targets:
            st = (b["s"], b.get("f"), b.get("d"))
            if last.get(c) != st:
                dt = round(s["w"] / 1000.0 - click, 3)
                print(f"dt={dt:7.3f} {hh(s['w'])} {c} {st[0]} f={st[1]} d={str(st[2])[:40]}")
                last[c] = st

print("--- group header changes ---")
lg = None
for s in samples:
    g = s.get("grp")
    sig = json.dumps(g, ensure_ascii=False) if g else None
    if sig != lg:
        print(f"dt={round(s['w'] / 1000.0 - click, 3):7.3f} {hh(s['w'])} grp={sig}")
        lg = sig

print("--- entities/messages change ticks (dt, ce, cm) in [ -5 .. 25 ] ---")
ticks = []
for s in samples:
    dt = s["w"] / 1000.0 - click
    if -5 <= dt <= 25 and (s.get("ce") or s.get("cm")):
        ticks.append((round(dt, 3), s.get("ce"), s.get("cm")))
print("change ticks n(win):", len(ticks))
for t in ticks[:60]:
    print(t)

print()
print("== case2 natural ==")
c2 = d["cases"]["natural_done"]
fire = 1791302492514 / 1000.0
print("fire:", hh(fire))
if c2.get("t_new_block_wall"):
    print("t_new_block:", hh(c2["t_new_block_wall"]), "dt_fire=", round(c2["t_new_block_wall"] - fire, 3))
if c2.get("t_done_wall"):
    print("t_done:", hh(c2["t_done_wall"]), "dt_fire=", round(c2["t_done_wall"] - fire, 3))
