# -*- coding: utf-8 -*-
"""Lane C · 补充校验：判定 D_div 前置条件的逐窗口评估 + i18n 1183 频率核算"""
import json
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(ROOT, "..", ".."))
PKG = os.path.join(REPO, "field_archive", "field_20261229_github_500", "blackbox_20261229_163446")


def jl(p):
    return json.load(open(os.path.join(PKG, p), encoding="utf-8"))


snap = jl("snapshot.json")
st = jl("state-timeline.json")
tr = st["transitions"]

export_ms = snap["meta"]["capturedAtMs"]
turns = snap["turnTrace"]["turns"]
print("turns:")
for t in turns:
    print("  ", t["turnId"], "prompted", t.get("promptModelVisibleAtMs"), "firstTool", t.get("firstToolAtMs"),
          "ended", t.get("endedAtMs"), "endReason", t.get("endReason"))

# 计算每个 session 的 busy 区间
def intervals(sid):
    out, cur = [], None
    for t in tr:
        if t["scope"] != "kernel" or t["sessionId"] != sid:
            continue
        if t["to"] == "busy" and t["from"] in (None, "idle"):
            cur = t["asOfMs"]
        elif t["to"] == "idle" and cur is not None:
            out.append((cur, t["asOfMs"]))
            cur = None
    if cur is not None:
        out.append((cur, export_ms))
    return out


print("\nD_div candidate windows per turn (静默窗起点=最后一个事件时刻, 需 ≥15s 且 核 idle):")
# 面向每个回合，从 prompted 起至 endedAt 或 next turn 之间，看待
for t in turns:
    sid = t["sessionId"]
    ivs = intervals(sid)
    print(f"\n{t['turnId']} busy_intervals={[(a, b) for a, b in ivs]}")
    # 该回合 busy 期内 是否有 >=15s 无事件
    for a, b in ivs:
        print(f"  busy {a}→{b} 时长 {(b-a)/1000:.1f}s")

# 检查 16:33 之后 ses_63k 是否已 idle 且 16:33:46 新回合 ses_tf7 开始
print("\nseq 141..226 段中 ses_63k 与 ses_tf7 交替:")
for t in tr:
    print("  ", t["asOfMs"], t["sessionId"], t["from"], "->", t["to"])

# 1183 次 i18n 平均频率（706 秒窗：07:26:26Z→08:34:46Z）
from datetime import datetime
a = datetime.fromisoformat("2026-12-29T07:26:26+00:00")
b = datetime.fromisoformat("2026-12-29T08:34:46+00:00")
dur = (b - a).total_seconds()
print(f"\ni18n 1183 次 / {dur:.0f}s = {1183/dur:.2f}/s")
# 175 桥 stderr / 3600s
a2 = datetime.fromisoformat("2026-12-29T07:34:43+00:00")
b2 = datetime.fromisoformat("2026-12-29T08:34:46+00:00")
dur2 = (b2 - a2).total_seconds()
print(f"桥 stderr 175 次 / {dur2:.0f}s = {175/dur2*60:.1f}/min")

# app_log_tail 窗口 31.1s 内 62 组 → 投影到 1h
print(f"tail 实测 62 次 POST / 31.1s = {62/31.1:.2f}/s = {62/31.1*3600:.0f}/h（若全程如此）")
print(f"若按 175 组/ 1h 平均 = {175/60:.1f}/min（远低于 tail 实测 119.7/min → 说明风暴是间歇性）")
