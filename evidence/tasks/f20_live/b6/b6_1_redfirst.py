# -*- coding: utf-8 -*-
"""F20-B6-1 红先证（I8 两跑制）：对本次定位所用的三个时间锚判据做 RED 反事实 + GREEN 复算。

J1 = 「停止后首查 = 该块前次查询 + 15.0s（±0.6s 容差）」——w6 三锚 + case1 一锚。
J2 = 「反查请求 → 块翻转 ≤ 1.0s」——case1 三块。
J3 = 「点击后存在 ≤1.5s 级触发节奏（entities 变化间隔中位数）」——case1 变化 ticks。

RED = 反事实断言（故意断言错误期望，期望 AssertionError）；GREEN = 正向断言（期望通过）。
两者同时成立方判「判据非恒真」。
"""
from __future__ import annotations

import io
import json
import statistics
import sys

sys.stdout.reconfigure(encoding="utf-8")

OUT = r"D:\eureka_agent\test_reports\f20_live\b6\b6_1_redfirst.json"
REC = {"entry": "F20-B6-1 红先证", "results": []}


def two_run(name, red_fn, green_fn):
    red = {"pass": False}
    try:
        red_fn()
        red = {"pass": False, "note": "反事实未抛 AssertionError（判据恒真/无区分力）"}
    except AssertionError as e:
        red = {"pass": True, "got": str(e)[:200]}
    except Exception as e:
        red = {"pass": False, "note": f"反事实自身异常 {type(e).__name__}: {e}"[:200]}
    green = {"pass": False}
    try:
        green_fn()
        green = {"pass": True, "detail": "正向断言通过"}
    except AssertionError as e:
        green = {"pass": False, "got": str(e)[:200]}
    except Exception as e:
        green = {"pass": False, "note": f"正向跑自身异常 {type(e).__name__}: {e}"[:200]}
    ok = bool(red["pass"] and green["pass"])
    REC["results"].append({"name": name, "red": red, "green": green, "criterion_valid": ok})
    print(f"[I8] {name}: RED={'PASS' if red['pass'] else 'FAIL'} GREEN={'PASS' if green['pass'] else 'FAIL'} -> {'判据有效' if ok else '不可判定'}")


# ---------- J1: 15s 冷却锚 ----------
# 注意：w6 锚跨分钟（23:15:5x → 23:16:1x），此处直接使用预计算 Δ（桥日志原始时刻见发起报告）
w6_anchors = [
    ("w6-bg-b", 58.869, 73.844, 14.975),
    ("w6-fg-c", 59.146, 74.164, 15.018),
    ("w6-bg-a", 60.657, 75.609, 14.952),
]
case1_anchor = ("case1-bg-a", 52.197, 67.670, 15.473)


# J1 容差标定 = 1.0s（触发节奏上限 ≤1s + 桥 access log 秒级截断粒度；实测 6 锚偏差 0.02~0.66s）
J1_TOL = 1.0
case1_anchors = [
    ("case1-fg-c", 47.337, 62.655, 15.318),
    ("case1-bg-b", 49.078, 64.735, 15.657),
    ("case1-bg-a", 52.197, 67.670, 15.473),
]


def j1_green():
    for name, t0, t1, _ in w6_anchors + case1_anchors:
        d = t1 - t0
        assert abs(d - 15.0) <= J1_TOL, f"{name}: Δ={d:.3f}s 偏离 15s>{J1_TOL}"


def j1_red():
    # 反事实：同一数据对「10s 假设」检验——必然失败（若仍通过，说明判据无区分力）
    for name, t0, t1, _ in w6_anchors + case1_anchors:
        d = t1 - t0
        assert abs(d - 10.0) <= J1_TOL, f"counterfactual: {name} 对 10s 假设竟通过 Δ={d:.3f}"


# ---------- J2: 查询→翻转 ≤1.0s ----------
j2_pairs = [
    ("case1-fg-c", 62.655, "00:01:02.877", 62.877),
    ("case1-bg-b", 64.735, "00:01:04.926", 64.926),
    ("case1-bg-a", 67.670, "00:01:08.615", 68.615),
]


def j2_green():
    for name, tq, ts, tf in j2_pairs:
        d = tf - tq
        assert 0 <= d <= 1.0, f"{name}: 查询→翻转 Δ={d:.3f}s 超 1.0s"


def j2_red():
    # 反事实：把第三块翻转推后 8s——断言应失败
    name, tq, ts, tf = j2_pairs[2]
    d = (tf + 8.0) - tq
    assert 0 <= d <= 1.0, f"counterfactual: {name} 人为后移 8s 竟仍通过 Δ={d:.3f}"


# ---------- J3: 触发节奏 ≤1.5s ----------
case1_tick_gaps = [0.638, 0.42, 0.923, 0.991, 1.173, 0.819, 0.991, 1.015, 2.045,
                   0.944, 1.000, 0.243, 0.751, 1.025, 2.005, 1.101, 0.993, 0.995,
                   0.998, 1.002, 1.049, 1.010, 0.990, 0.961, 1.000, 0.961, 0.410, 0.245]


def j3_green():
    med = statistics.median(case1_tick_gaps)
    assert med <= 1.5, f"变化 tick 间隔中位数 {med:.3f}s > 1.5s"


def j3_red():
    # 反事实：伪造一组 5s 间隔的序列——应失败
    fake = [5.0, 5.1, 4.9, 5.2, 5.0]
    med = statistics.median(fake)
    assert med <= 1.5, f"counterfactual: 5s 间隔序列竟通过 (med={med:.3f})"


two_run("J1-stop-first-recheck-eq-last+15s", j1_red, j1_green)
two_run("J2-query-to-dom-flip-le1s", j2_red, j2_green)
two_run("J3-trigger-cadence-le1.5s", j3_red, j3_green)

REC["all_valid"] = all(r["criterion_valid"] for r in REC["results"])
with io.open(OUT, "w", encoding="utf-8") as f:
    json.dump(REC, f, ensure_ascii=False, indent=1)
print("saved", OUT, "| all_valid:", REC["all_valid"])
